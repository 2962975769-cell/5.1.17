from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.utils import timezone
from datetime import timedelta
import logging

from .models import InteractionRecord, WeeklyAnalysis, LoveResonanceIndex, AnalysisReport
from .serializers import (
    InteractionRecordSerializer, WeeklyAnalysisSerializer,
    LoveResonanceIndexSerializer, AnalysisReportSerializer,
    ComprehensiveAnalysisSerializer, DimensionBreakdownSerializer,
    ResonanceTrendSerializer
)
from utils.permissions import IsCoupleMember
from utils.resonance_config import ResonanceConfig
from utils.resonance_data import ResonanceDataAccess
from utils.resonance_service import (
    ResonanceAnalysisService,
    WeeklyAnalysisService,
    ResonanceServiceFacade
)

logger = logging.getLogger(__name__)


class InteractionRecordViewSet(viewsets.ModelViewSet):
    queryset = InteractionRecord.objects.all()
    serializer_class = InteractionRecordSerializer
    permission_classes = [permissions.IsAuthenticated, IsCoupleMember]
    http_method_names = ['get']
    
    def get_queryset(self):
        user = self.request.user
        if not user.is_couple:
            return InteractionRecord.objects.none()
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        return InteractionRecord.objects.filter(couple=couple).order_by('-created_at')


class WeeklyAnalysisViewSet(viewsets.ModelViewSet):
    queryset = WeeklyAnalysis.objects.all()
    serializer_class = WeeklyAnalysisSerializer
    permission_classes = [permissions.IsAuthenticated, IsCoupleMember]
    http_method_names = ['get', 'post']
    
    def get_queryset(self):
        user = self.request.user
        if not user.is_couple:
            return WeeklyAnalysis.objects.none()
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        return WeeklyAnalysis.objects.filter(couple=couple).order_by('-week_start')
    
    @action(detail=False, methods=['get'])
    def latest(self, request):
        user = request.user
        if not user.is_couple:
            return Response({'detail': '您还没有配对'}, status=status.HTTP_404_NOT_FOUND)
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        latest_analysis = ResonanceServiceFacade.get_latest_weekly_analysis(couple)
        
        if not latest_analysis:
            return Response({'detail': '暂无分析报告'}, status=status.HTTP_404_NOT_FOUND)
        
        serializer = self.get_serializer(latest_analysis)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def claim(self, request, pk=None):
        user = request.user
        if not user.is_couple:
            return Response({'detail': '您还没有配对'}, status=status.HTTP_400_BAD_REQUEST)
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        try:
            service = WeeklyAnalysisService(couple)
            analysis = service.claim_analysis(pk, user)
            serializer = self.get_serializer(analysis)
            return Response(serializer.data)
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'])
    def generate(self, request):
        user = request.user
        if not user.is_couple:
            return Response({'detail': '您还没有配对'}, status=status.HTTP_400_BAD_REQUEST)
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        try:
            service = WeeklyAnalysisService(couple)
            
            start_date, end_date = service.get_week_dates()
            if service.check_analysis_exists(start_date, end_date):
                return Response(
                    {'detail': '本周报告已存在'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            analysis = service.create_weekly_analysis()
            
            serializer = self.get_serializer(analysis)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            logger.exception("生成周分析失败")
            return Response(
                {'detail': f'生成报告失败: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class LoveResonanceIndexViewSet(viewsets.ModelViewSet):
    queryset = LoveResonanceIndex.objects.all()
    serializer_class = LoveResonanceIndexSerializer
    permission_classes = [permissions.IsAuthenticated, IsCoupleMember]
    http_method_names = ['get']
    
    def get_queryset(self):
        user = self.request.user
        if not user.is_couple:
            return LoveResonanceIndex.objects.none()
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        return LoveResonanceIndex.objects.filter(couple=couple).order_by('-date')
    
    @action(detail=False, methods=['get'])
    def latest(self, request):
        user = request.user
        if not user.is_couple:
            return Response({'detail': '您还没有配对'}, status=status.HTTP_404_NOT_FOUND)
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        latest_index = ResonanceServiceFacade.get_previous_resonance_index(couple)
        
        if not latest_index:
            return Response({'detail': '暂无共鸣指数'}, status=status.HTTP_404_NOT_FOUND)
        
        serializer = self.get_serializer(latest_index)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def trend(self, request):
        user = request.user
        if not user.is_couple:
            return Response([])
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        days = int(request.query_params.get('days', 30))
        
        indices = LoveResonanceIndex.objects.filter(
            couple=couple
        ).order_by('-date')[:days]
        
        serializer = self.get_serializer(indices, many=True)
        return Response(serializer.data)


class AnalysisReportViewSet(viewsets.ModelViewSet):
    queryset = AnalysisReport.objects.all()
    serializer_class = AnalysisReportSerializer
    permission_classes = [permissions.IsAuthenticated, IsCoupleMember]
    http_method_names = ['get']
    
    def get_queryset(self):
        user = self.request.user
        if not user.is_couple:
            return AnalysisReport.objects.none()
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        return AnalysisReport.objects.filter(couple=couple).order_by('-created_at')


class ComprehensiveAnalysisViewSet(viewsets.ViewSet):
    permission_classes = [permissions.IsAuthenticated, IsCoupleMember]
    
    @action(detail=False, methods=['get'])
    def overview(self, request):
        user = request.user
        if not user.is_couple:
            return Response(
                {'detail': '您还没有配对'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        days = ResonanceConfig.analysis.DEFAULT_ANALYSIS_DAYS
        
        try:
            service = ResonanceAnalysisService(couple)
            resonance_result = service.calculate_resonance(days)
            
            latest_index = ResonanceServiceFacade.get_previous_resonance_index(couple)
            
            if latest_index:
                current_resonance = LoveResonanceIndexSerializer(latest_index).data
            else:
                level = service.get_resonance_level(resonance_result.total_score)
                current_resonance = {
                    'resonance_score': resonance_result.total_score,
                    'resonance_level': level,
                    'trend': ResonanceConfig.defaults.DEFAULT_TREND
                }
            
            indices = LoveResonanceIndex.objects.filter(
                couple=couple
            ).order_by('-date')[:7]
            
            trend_data = []
            for idx in reversed(indices):
                trend_data.append({
                    'date': idx.date,
                    'score': idx.resonance_score,
                    'level': idx.resonance_level,
                    'trend': idx.trend
                })
            
            weights = ResonanceConfig.dimension_weights
            dimension_breakdown = [
                {
                    'name': 'interaction',
                    'display_name': '互动维度',
                    'score': resonance_result.interaction_dimension,
                    'weight': weights.INTERACTION_WEIGHT
                },
                {
                    'name': 'emotion',
                    'display_name': '情感维度',
                    'score': resonance_result.emotion_dimension,
                    'weight': weights.EMOTION_WEIGHT
                },
                {
                    'name': 'sharing',
                    'display_name': '分享维度',
                    'score': resonance_result.sharing_dimension,
                    'weight': weights.SHARING_WEIGHT
                },
                {
                    'name': 'timing',
                    'display_name': '时机维度',
                    'score': resonance_result.timing_dimension,
                    'weight': weights.TIMING_WEIGHT
                }
            ]
            
            highlights = service.generate_highlights(days)
            
            resonance_dict = {
                'total_score': resonance_result.total_score,
                'interaction_dimension': resonance_result.interaction_dimension,
                'emotion_dimension': resonance_result.emotion_dimension,
                'sharing_dimension': resonance_result.sharing_dimension,
                'timing_dimension': resonance_result.timing_dimension,
            }
            suggestions = service.generate_suggestions(resonance_dict)
            
            data_access = ResonanceDataAccess(couple)
            highlight_data = data_access.get_highlight_data(days)
            
            stats = {
                'period_days': days,
                'total_diaries': highlight_data.diary_count,
                'total_emotions': highlight_data.emotion_count,
                'total_events': highlight_data.timeline_count,
                'total_interactions': highlight_data.interaction_count
            }
            
            data = {
                'current_resonance': current_resonance,
                'trend': trend_data,
                'dimension_breakdown': dimension_breakdown,
                'highlights': highlights,
                'suggestions': suggestions,
                'stats': stats,
                'calc_success': resonance_result.success,
                'calc_error': resonance_result.error_message
            }
            
            serializer = ComprehensiveAnalysisSerializer(data)
            return Response(serializer.data)
            
        except Exception as e:
            logger.exception("获取综合分析失败")
            return Response(
                {'detail': f'获取分析数据失败: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['get'])
    def calculate(self, request):
        user = request.user
        if not user.is_couple:
            return Response(
                {'detail': '您还没有配对'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        days_param = request.query_params.get('days')
        if days_param:
            try:
                days = int(days_param)
            except (ValueError, TypeError):
                days = ResonanceConfig.analysis.DEFAULT_ANALYSIS_DAYS
        else:
            days = ResonanceConfig.analysis.DEFAULT_ANALYSIS_DAYS
        
        try:
            service = ResonanceAnalysisService(couple)
            resonance_dict = service.get_resonance_result_dict(days)
            
            level = service.get_resonance_level(resonance_dict['total_score'])
            highlights = service.generate_highlights(days)
            suggestions = service.generate_suggestions(resonance_dict)
            
            return Response({
                'resonance_data': resonance_dict,
                'resonance_level': level,
                'highlights': highlights,
                'suggestions': suggestions
            })
            
        except Exception as e:
            logger.exception("计算共鸣指数失败")
            return Response(
                {'detail': f'计算失败: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

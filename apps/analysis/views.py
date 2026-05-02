from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.utils import timezone
from datetime import timedelta

from .models import InteractionRecord, WeeklyAnalysis, LoveResonanceIndex, AnalysisReport
from .serializers import (
    InteractionRecordSerializer, WeeklyAnalysisSerializer,
    LoveResonanceIndexSerializer, AnalysisReportSerializer,
    ComprehensiveAnalysisSerializer, DimensionBreakdownSerializer,
    ResonanceTrendSerializer
)
from utils.permissions import IsCoupleMember
from utils.love_resonance import LoveResonanceCalculator, create_weekly_analysis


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
        
        latest_analysis = WeeklyAnalysis.objects.filter(
            couple=couple
        ).order_by('-week_start').first()
        
        if not latest_analysis:
            return Response({'detail': '暂无分析报告'}, status=status.HTTP_404_NOT_FOUND)
        
        serializer = self.get_serializer(latest_analysis)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def claim(self, request, pk=None):
        analysis = self.get_object()
        
        if analysis.is_claimed:
            return Response(
                {'detail': '该报告已被领取'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user = request.user
        analysis.is_claimed = True
        analysis.claimed_at = timezone.now()
        analysis.claimed_by = user
        analysis.save(update_fields=['is_claimed', 'claimed_at', 'claimed_by'])
        
        serializer = self.get_serializer(analysis)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def generate(self, request):
        user = request.user
        if not user.is_couple:
            return Response({'detail': '您还没有配对'}, status=status.HTTP_400_BAD_REQUEST)
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=7)
        
        existing = WeeklyAnalysis.objects.filter(
            couple=couple,
            week_start=start_date,
            week_end=end_date
        ).first()
        
        if existing:
            return Response(
                {'detail': '本周报告已存在'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        analysis = create_weekly_analysis(couple)
        
        serializer = self.get_serializer(analysis)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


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
        
        latest_index = LoveResonanceIndex.objects.filter(
            couple=couple
        ).order_by('-date').first()
        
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
        
        calculator = LoveResonanceCalculator(couple)
        resonance_data = calculator.calculate_total_resonance(days=30)
        
        latest_index = LoveResonanceIndex.objects.filter(
            couple=couple
        ).order_by('-date').first()
        
        if latest_index:
            current_resonance = LoveResonanceIndexSerializer(latest_index).data
        else:
            level = calculator.get_resonance_level(resonance_data['total_score'])
            current_resonance = {
                'resonance_score': resonance_data['total_score'],
                'resonance_level': level,
                'trend': 'stable'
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
        
        dimension_breakdown = [
            {
                'name': 'interaction',
                'display_name': '互动维度',
                'score': resonance_data['interaction_dimension'],
                'weight': 0.30
            },
            {
                'name': 'emotion',
                'display_name': '情感维度',
                'score': resonance_data['emotion_dimension'],
                'weight': 0.30
            },
            {
                'name': 'sharing',
                'display_name': '分享维度',
                'score': resonance_data['sharing_dimension'],
                'weight': 0.25
            },
            {
                'name': 'timing',
                'display_name': '时机维度',
                'score': resonance_data['timing_dimension'],
                'weight': 0.15
            }
        ]
        
        highlights = calculator.generate_highlights(days=30)
        suggestions = calculator.generate_suggestions(resonance_data)
        
        from apps.diary.models import DiaryEntry
        from apps.emotion.models import EmotionRecord
        from apps.timeline.models import TimelineEvent
        
        end_date = timezone.now()
        start_date = end_date - timedelta(days=30)
        
        total_diaries = DiaryEntry.objects.filter(
            couple=couple,
            created_at__gte=start_date
        ).count()
        
        total_emotions = EmotionRecord.objects.filter(
            couple=couple,
            record_time__gte=start_date
        ).count()
        
        total_events = TimelineEvent.objects.filter(
            couple=couple,
            created_at__gte=start_date
        ).count()
        
        total_interactions = InteractionRecord.objects.filter(
            couple=couple,
            created_at__gte=start_date
        ).count()
        
        stats = {
            'period_days': 30,
            'total_diaries': total_diaries,
            'total_emotions': total_emotions,
            'total_events': total_events,
            'total_interactions': total_interactions
        }
        
        data = {
            'current_resonance': current_resonance,
            'trend': trend_data,
            'dimension_breakdown': dimension_breakdown,
            'highlights': highlights,
            'suggestions': suggestions,
            'stats': stats
        }
        
        serializer = ComprehensiveAnalysisSerializer(data)
        return Response(serializer.data)
    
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
        
        days = int(request.query_params.get('days', 30))
        
        calculator = LoveResonanceCalculator(couple)
        resonance_data = calculator.calculate_total_resonance(days=days)
        
        level = calculator.get_resonance_level(resonance_data['total_score'])
        
        highlights = calculator.generate_highlights(days=days)
        suggestions = calculator.generate_suggestions(resonance_data)
        
        return Response({
            'resonance_data': resonance_data,
            'resonance_level': level,
            'highlights': highlights,
            'suggestions': suggestions
        })

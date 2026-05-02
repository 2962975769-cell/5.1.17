from rest_framework import viewsets, status, permissions, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Count, Avg
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from datetime import timedelta
from collections import Counter

from .models import EmotionRecord, EmotionTag, DailyEmotionSummary, EmotionSync
from .serializers import (
    EmotionRecordSerializer, EmotionRecordCreateSerializer,
    EmotionTagSerializer, DailyEmotionSummarySerializer,
    EmotionSyncSerializer, EmotionStatisticsSerializer
)
from utils.permissions import IsCoupleMember
from apps.analysis.models import InteractionRecord


class EmotionRecordViewSet(viewsets.ModelViewSet):
    queryset = EmotionRecord.objects.all()
    permission_classes = [permissions.IsAuthenticated, IsCoupleMember]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['emotion_type', 'energy_level', 'is_shared']
    search_fields = ['note', 'triggers']
    ordering_fields = ['record_time', 'emotion_intensity']
    ordering = ['-record_time', '-created_at']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return EmotionRecordCreateSerializer
        return EmotionRecordSerializer
    
    def get_queryset(self):
        user = self.request.user
        if not user.is_couple:
            return EmotionRecord.objects.filter(user=user)
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        queryset = EmotionRecord.objects.filter(
            user=user
        ) | EmotionRecord.objects.filter(
            couple=couple,
            is_shared=True
        )
        
        queryset = queryset.distinct()
        
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')
        if start_date:
            queryset = queryset.filter(record_time__gte=start_date)
        if end_date:
            queryset = queryset.filter(record_time__lte=end_date)
        
        user_filter = self.request.query_params.get('user')
        if user_filter:
            if user_filter == 'me':
                queryset = queryset.filter(user=user)
            elif user_filter == 'partner':
                partner = couple.get_partner(user)
                queryset = queryset.filter(user=partner)
        
        return queryset
    
    def perform_create(self, serializer):
        user = self.request.user
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        serializer.save(user=user, couple=couple)
        
        partner = couple.get_partner(user) if couple else None
        if partner and serializer.validated_data.get('is_shared', True):
            InteractionRecord.objects.create(
                couple=couple,
                user=user,
                partner=partner,
                interaction_type='create_emotion',
                target_type='emotion_record',
                target_id=serializer.instance.id
            )
    
    @action(detail=False, methods=['get'])
    def today(self, request):
        today = timezone.now().date()
        user = request.user
        
        if not user.is_couple:
            records = EmotionRecord.objects.filter(user=user, record_time__date=today)
        else:
            couple = (getattr(user, 'couple_as_user1', None) or 
                      getattr(user, 'couple_as_user2', None))
            records = EmotionRecord.objects.filter(
                couple=couple,
                record_time__date=today,
                is_shared=True
            ) | EmotionRecord.objects.filter(
                user=user,
                record_time__date=today
            )
            records = records.distinct()
        
        records = records.order_by('-record_time')
        serializer = self.get_serializer(records, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def partner_today(self, request):
        user = request.user
        
        if not user.is_couple:
            return Response([])
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        partner = couple.get_partner(user)
        
        today = timezone.now().date()
        records = EmotionRecord.objects.filter(
            user=partner,
            record_time__date=today,
            is_shared=True
        ).order_by('-record_time')
        
        serializer = self.get_serializer(records, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        user = request.user
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        days = int(request.query_params.get('days', 30))
        end_date = timezone.now()
        start_date = end_date - timedelta(days=days)
        
        queryset = EmotionRecord.objects.filter(
            user=user,
            record_time__gte=start_date,
            record_time__lte=end_date
        )
        
        total_records = queryset.count()
        
        emotion_counts = queryset.values('emotion_type').annotate(
            count=Count('id')
        ).order_by('-count')
        
        emotion_distribution = {item['emotion_type']: item['count'] for item in emotion_counts}
        
        avg_intensity = queryset.aggregate(
            avg=Avg('emotion_intensity')
        )['avg'] or 0
        
        sentiment_scores = [record.get_sentiment_score() for record in queryset]
        avg_sentiment = sum(sentiment_scores) / len(sentiment_scores) if sentiment_scores else 0
        
        dominant_emotion = None
        dominant_count = 0
        if emotion_counts:
            dominant = emotion_counts[0]
            dominant_emotion = dominant['emotion_type']
            dominant_count = dominant['count']
        
        all_triggers = []
        for record in queryset:
            if record.triggers:
                all_triggers.extend(record.triggers)
        
        trigger_counter = Counter(all_triggers)
        common_triggers = [t[0] for t in trigger_counter.most_common(10)]
        
        data = {
            'total_records': total_records,
            'period_days': days,
            'emotion_distribution': emotion_distribution,
            'average_intensity': float(avg_intensity),
            'average_sentiment': float(avg_sentiment),
            'dominant_emotion': dominant_emotion,
            'dominant_emotion_count': dominant_count,
            'common_triggers': common_triggers
        }
        
        serializer = EmotionStatisticsSerializer(data)
        return Response(serializer.data)


class EmotionTagViewSet(viewsets.ModelViewSet):
    queryset = EmotionTag.objects.all()
    serializer_class = EmotionTagSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ['get']


class DailyEmotionSummaryViewSet(viewsets.ModelViewSet):
    queryset = DailyEmotionSummary.objects.all()
    serializer_class = DailyEmotionSummarySerializer
    permission_classes = [permissions.IsAuthenticated, IsCoupleMember]
    
    def get_queryset(self):
        user = self.request.user
        return DailyEmotionSummary.objects.filter(user=user).order_by('-date')


class EmotionSyncViewSet(viewsets.ModelViewSet):
    queryset = EmotionSync.objects.all()
    serializer_class = EmotionSyncSerializer
    permission_classes = [permissions.IsAuthenticated, IsCoupleMember]
    
    def get_queryset(self):
        user = self.request.user
        if not user.is_couple:
            return EmotionSync.objects.none()
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        return EmotionSync.objects.filter(couple=couple).order_by('-date')
    
    @action(detail=False, methods=['get'])
    def latest(self, request):
        user = request.user
        if not user.is_couple:
            return Response({'detail': '您还没有配对'}, status=status.HTTP_404_NOT_FOUND)
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        latest_sync = EmotionSync.objects.filter(couple=couple).order_by('-date').first()
        
        if not latest_sync:
            return Response({'detail': '暂无同步数据'}, status=status.HTTP_404_NOT_FOUND)
        
        serializer = self.get_serializer(latest_sync)
        return Response(serializer.data)

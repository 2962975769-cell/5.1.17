from dataclasses import dataclass
from datetime import datetime, date, timedelta
from typing import Any, Dict, List, Optional, Tuple
from django.db.models import Count, Avg, Q, F, ExpressionWrapper, fields
from django.utils import timezone

from apps.diary.models import DiaryEntry, Comment, Reaction
from apps.emotion.models import EmotionRecord, EmotionSync
from apps.analysis.models import InteractionRecord, WeeklyAnalysis, LoveResonanceIndex
from apps.timeline.models import TimelineEvent, TimelineComment
from .resonance_config import ResonanceConfig


@dataclass
class InteractionStats:
    user1_to_user2: int
    user2_to_user1: int
    total: int
    
    @property
    def balance_ratio(self) -> float:
        if self.total == 0:
            return 0.0
        return min(self.user1_to_user2, self.user2_to_user1) / max(self.user1_to_user2, self.user2_to_user1)


@dataclass
class EmotionStats:
    user1_count: int
    user2_count: int
    user1_avg_intensity: float
    user2_avg_intensity: float
    user1_types: List[str]
    user2_types: List[str]
    avg_sync_score: float


@dataclass
class SharingStats:
    user1_total: int
    user2_total: int
    user1_shared: int
    user2_shared: int
    timeline_count: int
    capsule_count: int
    
    @property
    def user1_sharing_ratio(self) -> float:
        return self.user1_shared / self.user1_total if self.user1_total > 0 else 0.0
    
    @property
    def user2_sharing_ratio(self) -> float:
        return self.user2_shared / self.user2_total if self.user2_total > 0 else 0.0
    
    @property
    def avg_sharing_ratio(self) -> float:
        return (self.user1_sharing_ratio + self.user2_sharing_ratio) / 2


@dataclass
class ResponseTimeStats:
    avg_response_hours: float
    total_comments: int
    
    def __post_init__(self):
        if self.avg_response_hours <= 0:
            self.avg_response_hours = ResonanceConfig.timing.DEFAULT_RESPONSE_HOURS


@dataclass
class ActivityOverlapStats:
    overlap_days: int
    total_days: int
    overlap_ratio: float


@dataclass
class WeeklyStats:
    user1_diary_count: int
    user2_diary_count: int
    user1_emotion_count: int
    user2_emotion_count: int
    interaction_count: int
    
    interaction_stats: InteractionStats
    emotion_stats: EmotionStats
    sharing_stats: SharingStats


@dataclass
class HighlightData:
    interaction_count: int
    emotion_count: int
    timeline_count: int
    diary_count: int


class ResonanceDataAccess:
    def __init__(self, couple):
        self.couple = couple
        self.user1 = couple.user1
        self.user2 = couple.user2
    
    def _get_date_range(self, days: int) -> Tuple[datetime, datetime]:
        end_date = timezone.now()
        start_date = end_date - timedelta(days=days)
        return start_date, end_date
    
    def get_interaction_stats(self, days: int) -> InteractionStats:
        start_date, end_date = self._get_date_range(days)
        
        base_query = InteractionRecord.objects.filter(
            couple=self.couple,
            created_at__gte=start_date,
            created_at__lte=end_date
        )
        
        user1_to_user2 = base_query.filter(
            user=self.user1,
            partner=self.user2
        ).count()
        
        user2_to_user1 = base_query.filter(
            user=self.user2,
            partner=self.user1
        ).count()
        
        return InteractionStats(
            user1_to_user2=user1_to_user2,
            user2_to_user1=user2_to_user1,
            total=user1_to_user2 + user2_to_user1
        )
    
    def get_emotion_stats(self, days: int) -> EmotionStats:
        start_date, end_date = self._get_date_range(days)
        
        base_query = EmotionRecord.objects.filter(
            record_time__gte=start_date,
            record_time__lte=end_date,
            is_shared=True
        ).select_related('user')
        
        user1_emotions = list(base_query.filter(user=self.user1))
        user2_emotions = list(base_query.filter(user=self.user2))
        
        user1_count = len(user1_emotions)
        user2_count = len(user2_emotions)
        
        user1_avg_intensity = ResonanceConfig.emotion.DEFAULT_INTENSITY
        user2_avg_intensity = ResonanceConfig.emotion.DEFAULT_INTENSITY
        
        if user1_count > 0:
            user1_avg_intensity = sum(e.emotion_intensity for e in user1_emotions) / user1_count
        
        if user2_count > 0:
            user2_avg_intensity = sum(e.emotion_intensity for e in user2_emotions) / user2_count
        
        user1_types = [e.emotion_type for e in user1_emotions]
        user2_types = [e.emotion_type for e in user2_emotions]
        
        sync_query = EmotionSync.objects.filter(
            couple=self.couple,
            date__gte=start_date.date()
        )
        
        avg_sync_score = ResonanceConfig.defaults.DEFAULT_SYNC_SCORE
        sync_count = sync_query.count()
        if sync_count > 0:
            avg_sync = sync_query.aggregate(Avg('sync_score'))['sync_score__avg']
            if avg_sync is not None:
                avg_sync_score = avg_sync
        
        return EmotionStats(
            user1_count=user1_count,
            user2_count=user2_count,
            user1_avg_intensity=user1_avg_intensity,
            user2_avg_intensity=user2_avg_intensity,
            user1_types=user1_types,
            user2_types=user2_types,
            avg_sync_score=avg_sync_score
        )
    
    def get_sharing_stats(self, days: int) -> SharingStats:
        start_date, end_date = self._get_date_range(days)
        
        base_diary_query = DiaryEntry.objects.filter(
            couple=self.couple,
            created_at__gte=start_date,
            created_at__lte=end_date
        )
        
        user1_entries = base_diary_query.filter(user=self.user1)
        user2_entries = base_diary_query.filter(user=self.user2)
        
        user1_total = user1_entries.count()
        user2_total = user2_entries.count()
        
        user1_shared = user1_entries.filter(is_shared=True).count()
        user2_shared = user2_entries.filter(is_shared=True).count()
        
        timeline_count = TimelineEvent.objects.filter(
            couple=self.couple,
            created_at__gte=start_date,
            created_at__lte=end_date
        ).count()
        
        return SharingStats(
            user1_total=user1_total,
            user2_total=user2_total,
            user1_shared=user1_shared,
            user2_shared=user2_shared,
            timeline_count=timeline_count,
            capsule_count=0
        )
    
    def get_response_time_stats(self, days: int) -> ResponseTimeStats:
        start_date, end_date = self._get_date_range(days)
        
        diary_comments = list(Comment.objects.filter(
            diary_entry__couple=self.couple,
            created_at__gte=start_date,
            created_at__lte=end_date
        ).select_related('diary_entry', 'user'))
        
        timeline_comments = list(TimelineComment.objects.filter(
            event__couple=self.couple,
            created_at__gte=start_date,
            created_at__lte=end_date
        ).select_related('event', 'user'))
        
        total_comments = len(diary_comments) + len(timeline_comments)
        
        response_times = []
        for comment in diary_comments:
            try:
                diary_entry = comment.diary_entry
                if comment.user != diary_entry.user:
                    delta = comment.created_at - diary_entry.created_at
                    response_times.append(delta.total_seconds() / 3600)
            except (AttributeError, TypeError):
                continue
        
        avg_response_hours = ResonanceConfig.timing.DEFAULT_RESPONSE_HOURS
        if response_times:
            avg_response_hours = sum(response_times) / len(response_times)
        
        return ResponseTimeStats(
            avg_response_hours=avg_response_hours,
            total_comments=total_comments
        )
    
    def get_activity_overlap_stats(self, days: int, pattern_days: Optional[int] = None) -> ActivityOverlapStats:
        if pattern_days is None:
            pattern_days = ResonanceConfig.timing.ACTIVITY_PATTERN_DAYS
        
        end_date = timezone.now()
        
        activity_patterns = []
        for i in range(pattern_days):
            day_start = end_date - timedelta(days=i + 1)
            day_end = end_date - timedelta(days=i)
            
            day_query = InteractionRecord.objects.filter(
                couple=self.couple,
                created_at__gte=day_start,
                created_at__lt=day_end
            )
            
            user1_active = day_query.filter(user=self.user1).exists()
            user2_active = day_query.filter(user=self.user2).exists()
            
            activity_patterns.append(user1_active and user2_active)
        
        overlap_days = sum(activity_patterns)
        total_days = len(activity_patterns) if activity_patterns else pattern_days
        
        overlap_ratio = (overlap_days / total_days) * 100 if total_days > 0 else 0
        
        return ActivityOverlapStats(
            overlap_days=overlap_days,
            total_days=total_days,
            overlap_ratio=overlap_ratio
        )
    
    def get_weekly_stats(self, start_date: date, end_date: date) -> WeeklyStats:
        start_datetime = datetime.combine(start_date, datetime.min.time())
        end_datetime = datetime.combine(end_date, datetime.max.time())
        
        if timezone.is_naive(start_datetime):
            start_datetime = timezone.make_aware(start_datetime)
        if timezone.is_naive(end_datetime):
            end_datetime = timezone.make_aware(end_datetime)
        
        diary_query = DiaryEntry.objects.filter(
            couple=self.couple,
            created_at__gte=start_datetime,
            created_at__lte=end_datetime
        )
        
        user1_diary_count = diary_query.filter(user=self.user1).count()
        user2_diary_count = diary_query.filter(user=self.user2).count()
        
        emotion_query = EmotionRecord.objects.filter(
            couple=self.couple,
            record_time__gte=start_datetime,
            record_time__lte=end_datetime
        )
        
        user1_emotion_count = emotion_query.filter(user=self.user1).count()
        user2_emotion_count = emotion_query.filter(user=self.user2).count()
        
        interaction_count = InteractionRecord.objects.filter(
            couple=self.couple,
            created_at__gte=start_datetime,
            created_at__lte=end_datetime
        ).count()
        
        days_diff = (end_date - start_date).days + 1
        
        return WeeklyStats(
            user1_diary_count=user1_diary_count,
            user2_diary_count=user2_diary_count,
            user1_emotion_count=user1_emotion_count,
            user2_emotion_count=user2_emotion_count,
            interaction_count=interaction_count,
            interaction_stats=self.get_interaction_stats(days_diff),
            emotion_stats=self.get_emotion_stats(days_diff),
            sharing_stats=self.get_sharing_stats(days_diff)
        )
    
    def get_highlight_data(self, days: int) -> HighlightData:
        start_date, end_date = self._get_date_range(days)
        
        interaction_count = InteractionRecord.objects.filter(
            couple=self.couple,
            created_at__gte=start_date,
            created_at__lte=end_date
        ).count()
        
        emotion_count = EmotionRecord.objects.filter(
            couple=self.couple,
            record_time__gte=start_date,
            record_time__lte=end_date,
            is_shared=True
        ).count()
        
        timeline_count = TimelineEvent.objects.filter(
            couple=self.couple,
            created_at__gte=start_date,
            created_at__lte=end_date
        ).count()
        
        diary_count = DiaryEntry.objects.filter(
            couple=self.couple,
            created_at__gte=start_date,
            created_at__lte=end_date,
            is_shared=True
        ).count()
        
        return HighlightData(
            interaction_count=interaction_count,
            emotion_count=emotion_count,
            timeline_count=timeline_count,
            diary_count=diary_count
        )
    
    def get_previous_resonance_index(self) -> Optional[LoveResonanceIndex]:
        return LoveResonanceIndex.objects.filter(
            couple=self.couple
        ).order_by('-date').first()
    
    def get_latest_weekly_analysis(self) -> Optional[WeeklyAnalysis]:
        return WeeklyAnalysis.objects.filter(
            couple=self.couple
        ).order_by('-week_start').first()


class ResonanceDataService:
    @staticmethod
    def get_data_access(couple) -> ResonanceDataAccess:
        return ResonanceDataAccess(couple)
    
    @staticmethod
    def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
        try:
            if denominator == 0:
                return default
            result = numerator / denominator
            return result if not (isinstance(result, float) and (result != result or abs(result) == float('inf'))) else default
        except (ZeroDivisionError, TypeError, ValueError):
            return default
    
    @staticmethod
    def safe_avg(values: List[float], default: float = 0.0) -> float:
        if not values:
            return default
        try:
            filtered = [v for v in values if v is not None and isinstance(v, (int, float))]
            if not filtered:
                return default
            return sum(filtered) / len(filtered)
        except (TypeError, ZeroDivisionError):
            return default
    
    @staticmethod
    def clamp(value: float, min_val: float, max_val: float) -> float:
        return max(min_val, min(max_val, value))

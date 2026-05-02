from django.db.models import Count, Avg, Q
from django.utils import timezone
from datetime import timedelta
from collections import Counter
import math

from apps.diary.models import DiaryEntry, Comment, Reaction
from apps.emotion.models import EmotionRecord, EmotionSync
from apps.analysis.models import InteractionRecord, WeeklyAnalysis, LoveResonanceIndex
from apps.timeline.models import TimelineEvent, TimelineComment


class LoveResonanceCalculator:
    INTERACTION_WEIGHT = 0.30
    EMOTION_WEIGHT = 0.30
    SHARING_WEIGHT = 0.25
    TIMING_WEIGHT = 0.15
    
    def __init__(self, couple):
        self.couple = couple
        self.user1 = couple.user1
        self.user2 = couple.user2
    
    def calculate_interaction_dimension(self, days=30):
        end_date = timezone.now()
        start_date = end_date - timedelta(days=days)
        
        user1_to_user2 = InteractionRecord.objects.filter(
            couple=self.couple,
            user=self.user1,
            partner=self.user2,
            created_at__gte=start_date,
            created_at__lte=end_date
        ).count()
        
        user2_to_user1 = InteractionRecord.objects.filter(
            couple=self.couple,
            user=self.user2,
            partner=self.user1,
            created_at__gte=start_date,
            created_at__lte=end_date
        ).count()
        
        total_interactions = user1_to_user2 + user2_to_user1
        
        if total_interactions == 0:
            return 0.0
        
        balance_ratio = min(user1_to_user2, user2_to_user1) / max(user1_to_user2, user2_to_user1)
        
        interaction_score = min(total_interactions / (days * 2) * 100, 100)
        balance_score = balance_ratio * 100
        
        return (interaction_score * 0.6) + (balance_score * 0.4)
    
    def calculate_emotion_dimension(self, days=30):
        end_date = timezone.now()
        start_date = end_date - timedelta(days=days)
        
        user1_emotions = EmotionRecord.objects.filter(
            user=self.user1,
            record_time__gte=start_date,
            record_time__lte=end_date,
            is_shared=True
        )
        
        user2_emotions = EmotionRecord.objects.filter(
            user=self.user2,
            record_time__gte=start_date,
            record_time__lte=end_date,
            is_shared=True
        )
        
        if user1_emotions.count() == 0 or user2_emotions.count() == 0:
            return 0.0
        
        user1_avg_intensity = user1_emotions.aggregate(Avg('emotion_intensity'))['emotion_intensity__avg'] or 5
        user2_avg_intensity = user2_emotions.aggregate(Avg('emotion_intensity'))['emotion_intensity__avg'] or 5
        
        intensity_similarity = 1 - abs(user1_avg_intensity - user2_avg_intensity) / 10
        
        user1_types = [e.emotion_type for e in user1_emotions]
        user2_types = [e.emotion_type for e in user2_emotions]
        
        user1_counter = Counter(user1_types)
        user2_counter = Counter(user2_types)
        
        all_types = set(user1_counter.keys()) | set(user2_counter.keys())
        if not all_types:
            type_similarity = 0
        else:
            matches = 0
            for emo_type in all_types:
                if emo_type in user1_counter and emo_type in user2_counter:
                    matches += 1
            type_similarity = matches / len(all_types)
        
        recent_syncs = EmotionSync.objects.filter(
            couple=self.couple,
            date__gte=start_date.date()
        )
        
        sync_score = 0
        if recent_syncs.count() > 0:
            avg_sync = recent_syncs.aggregate(Avg('sync_score'))['sync_score__avg'] or 50
            sync_score = avg_sync
        
        return (intensity_similarity * 30) + (type_similarity * 30) + (sync_score * 0.4)
    
    def calculate_sharing_dimension(self, days=30):
        end_date = timezone.now()
        start_date = end_date - timedelta(days=days)
        
        user1_entries = DiaryEntry.objects.filter(
            user=self.user1,
            couple=self.couple,
            created_at__gte=start_date,
            created_at__lte=end_date
        )
        
        user2_entries = DiaryEntry.objects.filter(
            user=self.user2,
            couple=self.couple,
            created_at__gte=start_date,
            created_at__lte=end_date
        )
        
        user1_shared = user1_entries.filter(is_shared=True).count()
        user2_shared = user2_entries.filter(is_shared=True).count()
        
        user1_total = user1_entries.count()
        user2_total = user2_entries.count()
        
        if user1_total == 0 or user2_total == 0:
            sharing_ratio = 0
        else:
            user1_ratio = user1_shared / user1_total if user1_total > 0 else 0
            user2_ratio = user2_shared / user2_total if user2_total > 0 else 0
            sharing_ratio = (user1_ratio + user2_ratio) / 2
        
        timeline_events = TimelineEvent.objects.filter(
            couple=self.couple,
            created_at__gte=start_date,
            created_at__lte=end_date
        ).count()
        
        capsule_count = 0
        
        sharing_score = sharing_ratio * 70
        content_score = min((user1_total + user2_total + timeline_events) / (days * 0.5) * 30, 30)
        
        return sharing_score + content_score
    
    def calculate_timing_dimension(self, days=30):
        end_date = timezone.now()
        start_date = end_date - timedelta(days=days)
        
        comments = Comment.objects.filter(
            diary_entry__couple=self.couple,
            created_at__gte=start_date,
            created_at__lte=end_date
        ).exclude(user__diary_entries__id__in=[])
        
        timeline_comments = TimelineComment.objects.filter(
            event__couple=self.couple,
            created_at__gte=start_date,
            created_at__lte=end_date
        )
        
        total_comments = comments.count() + timeline_comments.count()
        
        if total_comments == 0:
            return 0.0
        
        avg_response_hours = 24
        
        if comments.count() > 0:
            response_times = []
            for comment in comments:
                try:
                    diary_entry = comment.diary_entry
                    if comment.user != diary_entry.user:
                        delta = comment.created_at - diary_entry.created_at
                        response_times.append(delta.total_seconds() / 3600)
                except:
                    pass
            
            if response_times:
                avg_response_hours = sum(response_times) / len(response_times)
        
        response_score = max(0, 100 - (avg_response_hours * 2))
        
        activity_patterns = []
        for i in range(7):
            day_start = end_date - timedelta(days=i+1)
            day_end = end_date - timedelta(days=i)
            
            user1_activity = InteractionRecord.objects.filter(
                couple=self.couple,
                user=self.user1,
                created_at__gte=day_start,
                created_at__lt=day_end
            ).count() > 0
            
            user2_activity = InteractionRecord.objects.filter(
                couple=self.couple,
                user=self.user2,
                created_at__gte=day_start,
                created_at__lt=day_end
            ).count() > 0
            
            if user1_activity and user2_activity:
                activity_patterns.append(True)
            else:
                activity_patterns.append(False)
        
        if activity_patterns:
            overlap_score = (sum(activity_patterns) / len(activity_patterns)) * 100
        else:
            overlap_score = 0
        
        return (response_score * 0.6) + (overlap_score * 0.4)
    
    def calculate_total_resonance(self, days=30):
        interaction = self.calculate_interaction_dimension(days)
        emotion = self.calculate_emotion_dimension(days)
        sharing = self.calculate_sharing_dimension(days)
        timing = self.calculate_timing_dimension(days)
        
        total = (
            interaction * self.INTERACTION_WEIGHT +
            emotion * self.EMOTION_WEIGHT +
            sharing * self.SHARING_WEIGHT +
            timing * self.TIMING_WEIGHT
        )
        
        return {
            'total_score': round(total, 2),
            'interaction_dimension': round(interaction, 2),
            'emotion_dimension': round(emotion, 2),
            'sharing_dimension': round(sharing, 2),
            'timing_dimension': round(timing, 2),
            'days_analyzed': days
        }
    
    def get_resonance_level(self, score):
        if score >= 80:
            return 'excellent'
        elif score >= 60:
            return 'high'
        elif score >= 40:
            return 'medium'
        else:
            return 'low'
    
    def calculate_trend(self, current_score, previous_score):
        diff = current_score - previous_score
        if abs(diff) < 5:
            return 'stable'
        elif diff > 0:
            return 'up'
        else:
            return 'down'
    
    def generate_suggestions(self, resonance_data):
        suggestions = []
        
        if resonance_data['interaction_dimension'] < 40:
            suggestions.append({
                'category': '互动',
                'title': '增加互动频率',
                'description': '建议双方每天至少查看一次对方的日记或情绪记录，增加互动可以提升情感连接。',
                'priority': 'high'
            })
        
        if resonance_data['emotion_dimension'] < 40:
            suggestions.append({
                'category': '情绪',
                'title': '关注彼此情绪',
                'description': '建议多分享真实的情绪感受，并及时回应对方的情绪表达，这有助于建立更深的情感共鸣。',
                'priority': 'high'
            })
        
        if resonance_data['sharing_dimension'] < 40:
            suggestions.append({
                'category': '分享',
                'title': '提升分享意愿',
                'description': '尝试多记录日常点滴并设置为共享状态，共同创建时间轴事件可以增加共同回忆。',
                'priority': 'medium'
            })
        
        if resonance_data['timing_dimension'] < 40:
            suggestions.append({
                'category': '时机',
                'title': '及时回应',
                'description': '尝试在看到对方的分享后24小时内给予回应，及时的反馈可以让对方感受到被重视。',
                'priority': 'medium'
            })
        
        if resonance_data['total_score'] >= 80:
            suggestions.append({
                'category': '表扬',
                'title': '保持这份美好',
                'description': '你们的情感共鸣非常出色！继续保持这份真诚和互动，这份感情会越来越深厚。',
                'priority': 'low'
            })
        elif resonance_data['total_score'] >= 60:
            suggestions.append({
                'category': '鼓励',
                'title': '继续努力',
                'description': '你们的情感状态很好，还有提升空间。多关注细节，相信会越来越好！',
                'priority': 'low'
            })
        
        return suggestions
    
    def generate_highlights(self, days=30):
        highlights = []
        end_date = timezone.now()
        start_date = end_date - timedelta(days=days)
        
        interactions = InteractionRecord.objects.filter(
            couple=self.couple,
            created_at__gte=start_date,
            created_at__lte=end_date
        ).count()
        
        if interactions >= 10:
            highlights.append({
                'type': 'interaction',
                'title': '互动频繁',
                'description': f'本周共有 {interactions} 次互动，双方都很关注彼此。',
                'icon': '💬'
            })
        
        emotion_records = EmotionRecord.objects.filter(
            couple=self.couple,
            record_time__gte=start_date,
            record_time__lte=end_date,
            is_shared=True
        )
        
        if emotion_records.count() >= 5:
            highlights.append({
                'type': 'emotion',
                'title': '坦诚相待',
                'description': f'双方共分享了 {emotion_records.count()} 条情绪记录，真实的情感表达是最好的连接。',
                'icon': '💕'
            })
        
        timeline_events = TimelineEvent.objects.filter(
            couple=self.couple,
            created_at__gte=start_date,
            created_at__lte=end_date
        )
        
        if timeline_events.count() >= 1:
            highlights.append({
                'type': 'milestone',
                'title': '共同回忆',
                'description': f'创建了 {timeline_events.count()} 个时间轴事件，每一个都是值得珍藏的记忆。',
                'icon': '📅'
            })
        
        diary_entries = DiaryEntry.objects.filter(
            couple=self.couple,
            created_at__gte=start_date,
            created_at__lte=end_date,
            is_shared=True
        )
        
        if diary_entries.count() >= 3:
            highlights.append({
                'type': 'diary',
                'title': '用心记录',
                'description': f'分享了 {diary_entries.count()} 篇日记，文字里满是对生活的热爱。',
                'icon': '📝'
            })
        
        return highlights


def create_weekly_analysis(couple):
    calculator = LoveResonanceCalculator(couple)
    
    from django.utils import timezone
    from datetime import timedelta
    
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=7)
    
    resonance_data = calculator.calculate_total_resonance(days=7)
    
    user1 = couple.user1
    user2 = couple.user2
    
    user1_diaries = DiaryEntry.objects.filter(
        user=user1,
        couple=couple,
        created_at__date__gte=start_date,
        created_at__date__lte=end_date
    ).count()
    
    user2_diaries = DiaryEntry.objects.filter(
        user=user2,
        couple=couple,
        created_at__date__gte=start_date,
        created_at__date__lte=end_date
    ).count()
    
    user1_emotions = EmotionRecord.objects.filter(
        user=user1,
        record_time__date__gte=start_date,
        record_time__date__lte=end_date
    ).count()
    
    user2_emotions = EmotionRecord.objects.filter(
        user=user2,
        record_time__date__gte=start_date,
        record_time__date__lte=end_date
    ).count()
    
    interactions = InteractionRecord.objects.filter(
        couple=couple,
        created_at__date__gte=start_date,
        created_at__date__lte=end_date
    ).count()
    
    highlights = calculator.generate_highlights(days=7)
    suggestions = calculator.generate_suggestions(resonance_data)
    
    analysis = WeeklyAnalysis.objects.create(
        couple=couple,
        week_start=start_date,
        week_end=end_date,
        
        interaction_frequency_score=resonance_data['interaction_dimension'],
        emotion_sync_score=resonance_data['emotion_dimension'],
        sharing_willingness_score=resonance_data['sharing_dimension'],
        response_speed_score=resonance_data['timing_dimension'],
        
        total_love_score=resonance_data['total_score'],
        
        user1_diary_count=user1_diaries,
        user2_diary_count=user2_diaries,
        
        user1_emotion_count=user1_emotions,
        user2_emotion_count=user2_emotions,
        
        interaction_count=interactions,
        
        highlights=highlights,
        suggestions=suggestions
    )
    
    previous_index = LoveResonanceIndex.objects.filter(
        couple=couple
    ).order_by('-date').first()
    
    trend = 'stable'
    if previous_index:
        trend = calculator.calculate_trend(
            resonance_data['total_score'],
            previous_index.resonance_score
        )
    
    resonance_level = calculator.get_resonance_level(resonance_data['total_score'])
    
    LoveResonanceIndex.objects.create(
        couple=couple,
        date=end_date,
        
        resonance_score=resonance_data['total_score'],
        resonance_level=resonance_level,
        
        interaction_dimension=resonance_data['interaction_dimension'],
        emotion_dimension=resonance_data['emotion_dimension'],
        sharing_dimension=resonance_data['sharing_dimension'],
        timing_dimension=resonance_data['timing_dimension'],
        
        trend=trend
    )
    
    return analysis

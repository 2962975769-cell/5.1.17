import logging
from abc import ABC, abstractmethod
from collections import Counter
from dataclasses import dataclass
from datetime import timedelta
from typing import Any, Dict, List, Optional, Tuple

from .resonance_config import ResonanceConfig
from .resonance_data import (
    ResonanceDataAccess, ResonanceDataService,
    InteractionStats, EmotionStats, SharingStats,
    ResponseTimeStats, ActivityOverlapStats, HighlightData
)

logger = logging.getLogger(__name__)


@dataclass
class DimensionResult:
    score: float
    details: Dict[str, Any]
    success: bool = True
    error_message: Optional[str] = None


@dataclass
class ResonanceResult:
    total_score: float
    interaction_dimension: float
    emotion_dimension: float
    sharing_dimension: float
    timing_dimension: float
    days_analyzed: int
    details: Dict[str, Any]
    success: bool = True
    error_message: Optional[str] = None


class BaseDimensionCalculator(ABC):
    def __init__(self, config):
        self.config = config
    
    @abstractmethod
    def calculate(self, data_access: ResonanceDataAccess, days: int) -> DimensionResult:
        pass
    
    def _create_error_result(self, error_message: str) -> DimensionResult:
        logger.warning(f"维度计算错误: {error_message}")
        return DimensionResult(
            score=ResonanceConfig.defaults.DEFAULT_SCORE,
            details={'error': error_message},
            success=False,
            error_message=error_message
        )


class InteractionDimensionCalculator(BaseDimensionCalculator):
    def __init__(self):
        super().__init__(ResonanceConfig.interaction)
    
    def calculate(self, data_access: ResonanceDataAccess, days: int) -> DimensionResult:
        try:
            stats = data_access.get_interaction_stats(days)
            
            if stats.total == 0:
                return DimensionResult(
                    score=0.0,
                    details={
                        'user1_to_user2': 0,
                        'user2_to_user1': 0,
                        'total': 0,
                        'balance_ratio': 0.0,
                        'interaction_score': 0.0,
                        'balance_score': 0.0
                    },
                    success=True
                )
            
            interaction_score = ResonanceDataService.clamp(
                stats.total / (days * self.config.DAILY_EXPECTED_INTERACTIONS) * 100,
                0.0,
                self.config.MAX_INTERACTION_SCORE
            )
            
            balance_score = stats.balance_ratio * 100
            
            total_score = (
                interaction_score * self.config.INTERACTION_SCORE_WEIGHT +
                balance_score * self.config.BALANCE_SCORE_WEIGHT
            )
            
            return DimensionResult(
                score=round(total_score, ResonanceConfig.analysis.DECIMAL_PRECISION),
                details={
                    'user1_to_user2': stats.user1_to_user2,
                    'user2_to_user1': stats.user2_to_user1,
                    'total': stats.total,
                    'balance_ratio': round(stats.balance_ratio, 4),
                    'interaction_score': round(interaction_score, 2),
                    'balance_score': round(balance_score, 2)
                },
                success=True
            )
            
        except Exception as e:
            logger.exception("互动维度计算异常")
            return self._create_error_result(f"互动维度计算失败: {str(e)}")


class EmotionDimensionCalculator(BaseDimensionCalculator):
    def __init__(self):
        super().__init__(ResonanceConfig.emotion)
    
    def calculate(self, data_access: ResonanceDataAccess, days: int) -> DimensionResult:
        try:
            stats = data_access.get_emotion_stats(days)
            
            if stats.user1_count == 0 or stats.user2_count == 0:
                return DimensionResult(
                    score=0.0,
                    details={
                        'user1_count': stats.user1_count,
                        'user2_count': stats.user2_count,
                        'reason': '至少一方没有情绪记录'
                    },
                    success=True
                )
            
            intensity_diff = abs(stats.user1_avg_intensity - stats.user2_avg_intensity)
            intensity_similarity = 1 - intensity_diff / self.config.MAX_INTENSITY
            intensity_similarity = ResonanceDataService.clamp(intensity_similarity, 0.0, 1.0)
            
            user1_counter = Counter(stats.user1_types)
            user2_counter = Counter(stats.user2_types)
            
            all_types = set(user1_counter.keys()) | set(user2_counter.keys())
            type_similarity = 0.0
            
            if all_types:
                matches = sum(
                    1 for emo_type in all_types
                    if emo_type in user1_counter and emo_type in user2_counter
                )
                type_similarity = ResonanceDataService.safe_divide(matches, len(all_types), 0.0)
            
            sync_score = stats.avg_sync_score
            
            total_score = (
                intensity_similarity * self.config.INTENSITY_SIMILARITY_WEIGHT +
                type_similarity * self.config.TYPE_SIMILARITY_WEIGHT +
                sync_score * self.config.SYNC_SCORE_WEIGHT
            )
            
            total_score = ResonanceDataService.clamp(total_score, 0.0, 100.0)
            
            return DimensionResult(
                score=round(total_score, ResonanceConfig.analysis.DECIMAL_PRECISION),
                details={
                    'user1_count': stats.user1_count,
                    'user2_count': stats.user2_count,
                    'user1_avg_intensity': round(stats.user1_avg_intensity, 2),
                    'user2_avg_intensity': round(stats.user2_avg_intensity, 2),
                    'intensity_similarity': round(intensity_similarity, 4),
                    'type_similarity': round(type_similarity, 4),
                    'sync_score': round(sync_score, 2)
                },
                success=True
            )
            
        except Exception as e:
            logger.exception("情绪维度计算异常")
            return self._create_error_result(f"情绪维度计算失败: {str(e)}")


class SharingDimensionCalculator(BaseDimensionCalculator):
    def __init__(self):
        super().__init__(ResonanceConfig.sharing)
    
    def calculate(self, data_access: ResonanceDataAccess, days: int) -> DimensionResult:
        try:
            stats = data_access.get_sharing_stats(days)
            
            sharing_ratio = stats.avg_sharing_ratio
            
            if stats.user1_total == 0 and stats.user2_total == 0:
                sharing_ratio = 0.0
            
            sharing_score = sharing_ratio * self.config.SHARING_RATIO_WEIGHT
            
            total_content = stats.user1_total + stats.user2_total + stats.timeline_count
            expected_content = days * self.config.DAILY_EXPECTED_CONTENT
            
            content_score = ResonanceDataService.clamp(
                ResonanceDataService.safe_divide(total_content, expected_content, 0.0) * 30,
                0.0,
                self.config.CONTENT_SCORE_MAX
            )
            
            total_score = sharing_score + content_score
            total_score = ResonanceDataService.clamp(total_score, 0.0, 100.0)
            
            return DimensionResult(
                score=round(total_score, ResonanceConfig.analysis.DECIMAL_PRECISION),
                details={
                    'user1_total': stats.user1_total,
                    'user2_total': stats.user2_total,
                    'user1_shared': stats.user1_shared,
                    'user2_shared': stats.user2_shared,
                    'timeline_count': stats.timeline_count,
                    'user1_sharing_ratio': round(stats.user1_sharing_ratio, 4),
                    'user2_sharing_ratio': round(stats.user2_sharing_ratio, 4),
                    'avg_sharing_ratio': round(sharing_ratio, 4),
                    'sharing_score': round(sharing_score, 2),
                    'content_score': round(content_score, 2),
                    'total_content': total_content
                },
                success=True
            )
            
        except Exception as e:
            logger.exception("分享维度计算异常")
            return self._create_error_result(f"分享维度计算失败: {str(e)}")


class TimingDimensionCalculator(BaseDimensionCalculator):
    def __init__(self):
        super().__init__(ResonanceConfig.timing)
    
    def calculate(self, data_access: ResonanceDataAccess, days: int) -> DimensionResult:
        try:
            response_stats = data_access.get_response_time_stats(days)
            overlap_stats = data_access.get_activity_overlap_stats(
                days, self.config.ACTIVITY_PATTERN_DAYS
            )
            
            if response_stats.total_comments == 0:
                avg_response_hours = self.config.DEFAULT_RESPONSE_HOURS
            else:
                avg_response_hours = response_stats.avg_response_hours
            
            response_score = max(
                0.0,
                self.config.MAX_RESPONSE_SCORE - (avg_response_hours * self.config.RESPONSE_PENALTY_PER_HOUR)
            )
            
            overlap_score = overlap_stats.overlap_ratio
            
            total_score = (
                response_score * self.config.RESPONSE_SCORE_WEIGHT +
                overlap_score * self.config.OVERLAP_SCORE_WEIGHT
            )
            
            total_score = ResonanceDataService.clamp(total_score, 0.0, 100.0)
            
            return DimensionResult(
                score=round(total_score, ResonanceConfig.analysis.DECIMAL_PRECISION),
                details={
                    'total_comments': response_stats.total_comments,
                    'avg_response_hours': round(avg_response_hours, 2),
                    'response_score': round(response_score, 2),
                    'overlap_days': overlap_stats.overlap_days,
                    'total_days': overlap_stats.total_days,
                    'overlap_ratio': round(overlap_stats.overlap_ratio, 2),
                    'overlap_score': round(overlap_score, 2)
                },
                success=True
            )
            
        except Exception as e:
            logger.exception("时机维度计算异常")
            return self._create_error_result(f"时机维度计算失败: {str(e)}")


class LoveResonanceCalculator:
    def __init__(self, couple):
        self.couple = couple
        self.data_access = ResonanceDataAccess(couple)
        self.config = ResonanceConfig
        
        self.interaction_calc = InteractionDimensionCalculator()
        self.emotion_calc = EmotionDimensionCalculator()
        self.sharing_calc = SharingDimensionCalculator()
        self.timing_calc = TimingDimensionCalculator()
    
    def calculate_interaction_dimension(self, days: int = None) -> DimensionResult:
        if days is None:
            days = self.config.analysis.DEFAULT_ANALYSIS_DAYS
        return self.interaction_calc.calculate(self.data_access, days)
    
    def calculate_emotion_dimension(self, days: int = None) -> DimensionResult:
        if days is None:
            days = self.config.analysis.DEFAULT_ANALYSIS_DAYS
        return self.emotion_calc.calculate(self.data_access, days)
    
    def calculate_sharing_dimension(self, days: int = None) -> DimensionResult:
        if days is None:
            days = self.config.analysis.DEFAULT_ANALYSIS_DAYS
        return self.sharing_calc.calculate(self.data_access, days)
    
    def calculate_timing_dimension(self, days: int = None) -> DimensionResult:
        if days is None:
            days = self.config.analysis.DEFAULT_ANALYSIS_DAYS
        return self.timing_calc.calculate(self.data_access, days)
    
    def calculate_total_resonance(self, days: int = None) -> ResonanceResult:
        if days is None:
            days = self.config.analysis.DEFAULT_ANALYSIS_DAYS
        
        try:
            interaction_result = self.calculate_interaction_dimension(days)
            emotion_result = self.calculate_emotion_dimension(days)
            sharing_result = self.calculate_sharing_dimension(days)
            timing_result = self.calculate_timing_dimension(days)
            
            total_score = (
                interaction_result.score * self.config.dimension_weights.INTERACTION_WEIGHT +
                emotion_result.score * self.config.dimension_weights.EMOTION_WEIGHT +
                sharing_result.score * self.config.dimension_weights.SHARING_WEIGHT +
                timing_result.score * self.config.dimension_weights.TIMING_WEIGHT
            )
            
            total_score = ResonanceDataService.clamp(total_score, 0.0, 100.0)
            
            all_success = (
                interaction_result.success and
                emotion_result.success and
                sharing_result.success and
                timing_result.success
            )
            
            error_messages = []
            if not interaction_result.success:
                error_messages.append(interaction_result.error_message)
            if not emotion_result.success:
                error_messages.append(emotion_result.error_message)
            if not sharing_result.success:
                error_messages.append(sharing_result.error_message)
            if not timing_result.success:
                error_messages.append(timing_result.error_message)
            
            return ResonanceResult(
                total_score=round(total_score, self.config.analysis.DECIMAL_PRECISION),
                interaction_dimension=round(interaction_result.score, self.config.analysis.DECIMAL_PRECISION),
                emotion_dimension=round(emotion_result.score, self.config.analysis.DECIMAL_PRECISION),
                sharing_dimension=round(sharing_result.score, self.config.analysis.DECIMAL_PRECISION),
                timing_dimension=round(timing_result.score, self.config.analysis.DECIMAL_PRECISION),
                days_analyzed=days,
                details={
                    'interaction': interaction_result.details,
                    'emotion': emotion_result.details,
                    'sharing': sharing_result.details,
                    'timing': timing_result.details
                },
                success=all_success,
                error_message='; '.join(error_messages) if error_messages else None
            )
            
        except Exception as e:
            logger.exception("总共鸣指数计算异常")
            return ResonanceResult(
                total_score=ResonanceConfig.defaults.DEFAULT_SCORE,
                interaction_dimension=ResonanceConfig.defaults.DEFAULT_SCORE,
                emotion_dimension=ResonanceConfig.defaults.DEFAULT_SCORE,
                sharing_dimension=ResonanceConfig.defaults.DEFAULT_SCORE,
                timing_dimension=ResonanceConfig.defaults.DEFAULT_SCORE,
                days_analyzed=days,
                details={'error': str(e)},
                success=False,
                error_message=f"总共鸣指数计算失败: {str(e)}"
            )
    
    def get_resonance_level(self, score: float) -> str:
        try:
            config = self.config.resonance_level
            for level, (lower, upper) in config.LEVELS.items():
                if lower <= score < upper:
                    return level
            return ResonanceConfig.defaults.DEFAULT_LEVEL
        except Exception as e:
            logger.exception(f"获取共鸣等级异常，分数: {score}")
            return ResonanceConfig.defaults.DEFAULT_LEVEL
    
    def calculate_trend(self, current_score: float, previous_score: float) -> str:
        try:
            if previous_score is None:
                return ResonanceConfig.defaults.DEFAULT_TREND
            
            diff = current_score - previous_score
            threshold = self.config.trend.STABLE_THRESHOLD
            
            if abs(diff) < threshold:
                return 'stable'
            elif diff > 0:
                return 'up'
            else:
                return 'down'
        except Exception as e:
            logger.exception(f"计算趋势异常，当前: {current_score}, 之前: {previous_score}")
            return ResonanceConfig.defaults.DEFAULT_TREND
    
    def generate_suggestions(self, resonance_data: Dict[str, Any]) -> List[Dict]:
        suggestions = []
        templates = self.config.suggestion.SUGGESTION_TEMPLATES
        threshold = self.config.suggestion.LOW_SCORE_THRESHOLD
        
        try:
            if resonance_data.get('interaction_dimension', 0) < threshold:
                suggestions.append(templates['interaction_low'].copy())
            
            if resonance_data.get('emotion_dimension', 0) < threshold:
                suggestions.append(templates['emotion_low'].copy())
            
            if resonance_data.get('sharing_dimension', 0) < threshold:
                suggestions.append(templates['sharing_low'].copy())
            
            if resonance_data.get('timing_dimension', 0) < threshold:
                suggestions.append(templates['timing_low'].copy())
            
            total_score = resonance_data.get('total_score', 0)
            if total_score >= self.config.suggestion.EXCELLENT_SCORE_THRESHOLD:
                suggestions.append(templates['excellent'].copy())
            elif total_score >= self.config.suggestion.GOOD_SCORE_THRESHOLD:
                suggestions.append(templates['good'].copy())
        
        except Exception as e:
            logger.exception(f"生成建议异常，数据: {resonance_data}")
        
        return suggestions
    
    def generate_highlights(self, days: int = None) -> List[Dict]:
        if days is None:
            days = self.config.analysis.DEFAULT_ANALYSIS_DAYS
        
        highlights = []
        templates = self.config.highlight.HIGHLIGHT_TEMPLATES
        config = self.config.highlight
        
        try:
            highlight_data = self.data_access.get_highlight_data(days)
            
            if highlight_data.interaction_count >= config.INTERACTION_HIGHLIGHT_THRESHOLD:
                template = templates['interaction'].copy()
                template['description'] = f'本周共有 {highlight_data.interaction_count} 次互动，双方都很关注彼此。'
                highlights.append(template)
            
            if highlight_data.emotion_count >= config.EMOTION_HIGHLIGHT_THRESHOLD:
                template = templates['emotion'].copy()
                template['description'] = f'双方共分享了 {highlight_data.emotion_count} 条情绪记录，真实的情感表达是最好的连接。'
                highlights.append(template)
            
            if highlight_data.timeline_count >= config.TIMELINE_HIGHLIGHT_THRESHOLD:
                template = templates['milestone'].copy()
                template['description'] = f'创建了 {highlight_data.timeline_count} 个时间轴事件，每一个都是值得珍藏的记忆。'
                highlights.append(template)
            
            if highlight_data.diary_count >= config.DIARY_HIGHLIGHT_THRESHOLD:
                template = templates['diary'].copy()
                template['description'] = f'分享了 {highlight_data.diary_count} 篇日记，文字里满是对生活的热爱。'
                highlights.append(template)
        
        except Exception as e:
            logger.exception(f"生成亮点异常，天数: {days}")
        
        return highlights

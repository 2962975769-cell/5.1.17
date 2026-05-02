from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass
class DimensionWeights:
    INTERACTION_WEIGHT: float = 0.30
    EMOTION_WEIGHT: float = 0.30
    SHARING_WEIGHT: float = 0.25
    TIMING_WEIGHT: float = 0.15
    
    @property
    def total(self) -> float:
        return self.INTERACTION_WEIGHT + self.EMOTION_WEIGHT + self.SHARING_WEIGHT + self.TIMING_WEIGHT


@dataclass
class InteractionConfig:
    DAILY_EXPECTED_INTERACTIONS: float = 2.0
    INTERACTION_SCORE_WEIGHT: float = 0.6
    BALANCE_SCORE_WEIGHT: float = 0.4
    MAX_INTERACTION_SCORE: float = 100.0


@dataclass
class EmotionConfig:
    INTENSITY_SIMILARITY_WEIGHT: float = 30.0
    TYPE_SIMILARITY_WEIGHT: float = 30.0
    SYNC_SCORE_WEIGHT: float = 0.4
    DEFAULT_INTENSITY: float = 5.0
    MAX_INTENSITY: float = 10.0


@dataclass
class SharingConfig:
    SHARING_RATIO_WEIGHT: float = 70.0
    DAILY_EXPECTED_CONTENT: float = 0.5
    CONTENT_SCORE_MAX: float = 30.0


@dataclass
class TimingConfig:
    RESPONSE_SCORE_WEIGHT: float = 0.6
    OVERLAP_SCORE_WEIGHT: float = 0.4
    DEFAULT_RESPONSE_HOURS: float = 24.0
    RESPONSE_PENALTY_PER_HOUR: float = 2.0
    ACTIVITY_PATTERN_DAYS: int = 7
    MAX_RESPONSE_SCORE: float = 100.0


@dataclass
class ResonanceLevelConfig:
    EXCELLENT_THRESHOLD: float = 80.0
    HIGH_THRESHOLD: float = 60.0
    MEDIUM_THRESHOLD: float = 40.0
    
    LEVELS: Dict[str, Tuple[float, float]] = None
    
    def __post_init__(self):
        if self.LEVELS is None:
            self.LEVELS = {
                'excellent': (self.EXCELLENT_THRESHOLD, float('inf')),
                'high': (self.HIGH_THRESHOLD, self.EXCELLENT_THRESHOLD),
                'medium': (self.MEDIUM_THRESHOLD, self.HIGH_THRESHOLD),
                'low': (float('-inf'), self.MEDIUM_THRESHOLD),
            }


@dataclass
class TrendConfig:
    STABLE_THRESHOLD: float = 5.0


@dataclass
class SuggestionConfig:
    LOW_SCORE_THRESHOLD: float = 40.0
    EXCELLENT_SCORE_THRESHOLD: float = 80.0
    GOOD_SCORE_THRESHOLD: float = 60.0
    
    SUGGESTION_TEMPLATES: Dict[str, Dict] = None
    
    def __post_init__(self):
        if self.SUGGESTION_TEMPLATES is None:
            self.SUGGESTION_TEMPLATES = {
                'interaction_low': {
                    'category': '互动',
                    'title': '增加互动频率',
                    'description': '建议双方每天至少查看一次对方的日记或情绪记录，增加互动可以提升情感连接。',
                    'priority': 'high'
                },
                'emotion_low': {
                    'category': '情绪',
                    'title': '关注彼此情绪',
                    'description': '建议多分享真实的情绪感受，并及时回应对方的情绪表达，这有助于建立更深的情感共鸣。',
                    'priority': 'high'
                },
                'sharing_low': {
                    'category': '分享',
                    'title': '提升分享意愿',
                    'description': '尝试多记录日常点滴并设置为共享状态，共同创建时间轴事件可以增加共同回忆。',
                    'priority': 'medium'
                },
                'timing_low': {
                    'category': '时机',
                    'title': '及时回应',
                    'description': '尝试在看到对方的分享后24小时内给予回应，及时的反馈可以让对方感受到被重视。',
                    'priority': 'medium'
                },
                'excellent': {
                    'category': '表扬',
                    'title': '保持这份美好',
                    'description': '你们的情感共鸣非常出色！继续保持这份真诚和互动，这份感情会越来越深厚。',
                    'priority': 'low'
                },
                'good': {
                    'category': '鼓励',
                    'title': '继续努力',
                    'description': '你们的情感状态很好，还有提升空间。多关注细节，相信会越来越好！',
                    'priority': 'low'
                },
            }


@dataclass
class HighlightConfig:
    INTERACTION_HIGHLIGHT_THRESHOLD: int = 10
    EMOTION_HIGHLIGHT_THRESHOLD: int = 5
    TIMELINE_HIGHLIGHT_THRESHOLD: int = 1
    DIARY_HIGHLIGHT_THRESHOLD: int = 3
    
    HIGHLIGHT_TEMPLATES: Dict[str, Dict] = None
    
    def __post_init__(self):
        if self.HIGHLIGHT_TEMPLATES is None:
            self.HIGHLIGHT_TEMPLATES = {
                'interaction': {
                    'type': 'interaction',
                    'title': '互动频繁',
                    'icon': '💬'
                },
                'emotion': {
                    'type': 'emotion',
                    'title': '坦诚相待',
                    'icon': '💕'
                },
                'milestone': {
                    'type': 'milestone',
                    'title': '共同回忆',
                    'icon': '📅'
                },
                'diary': {
                    'type': 'diary',
                    'title': '用心记录',
                    'icon': '📝'
                },
            }


@dataclass
class AnalysisConfig:
    DEFAULT_ANALYSIS_DAYS: int = 30
    WEEKLY_ANALYSIS_DAYS: int = 7
    DECIMAL_PRECISION: int = 2


@dataclass
class DefaultValues:
    DEFAULT_INTENSITY: float = 5.0
    DEFAULT_SYNC_SCORE: float = 50.0
    DEFAULT_RESPONSE_HOURS: float = 24.0
    DEFAULT_SHARING_RATIO: float = 0.0
    DEFAULT_SCORE: float = 0.0
    DEFAULT_TREND: str = 'stable'
    DEFAULT_LEVEL: str = 'medium'


class ResonanceConfig:
    dimension_weights = DimensionWeights()
    interaction = InteractionConfig()
    emotion = EmotionConfig()
    sharing = SharingConfig()
    timing = TimingConfig()
    resonance_level = ResonanceLevelConfig()
    trend = TrendConfig()
    suggestion = SuggestionConfig()
    highlight = HighlightConfig()
    analysis = AnalysisConfig()
    defaults = DefaultValues()
    
    @classmethod
    def validate_config(cls) -> bool:
        total_weight = cls.dimension_weights.total
        if abs(total_weight - 1.0) > 0.001:
            raise ValueError(f"维度权重之和应为1.0，当前为{total_weight}")
        return True


try:
    ResonanceConfig.validate_config()
except ValueError as e:
    import warnings
    warnings.warn(f"配置验证警告: {e}")

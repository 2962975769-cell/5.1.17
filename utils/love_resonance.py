import warnings
import logging

warnings.warn(
    "utils.love_resonance 模块已弃用，请使用以下新模块替代：\n"
    "  - utils.resonance_config: 配置常量\n"
    "  - utils.resonance_data: 数据访问层\n"
    "  - utils.resonance_calculator: 计算器类\n"
    "  - utils.resonance_service: 服务层\n"
    "原有的 LoveResonanceCalculator 和 create_weekly_analysis 函数仍可使用，"
    "但它们已被重构为新模块的包装器，建议尽快迁移到新API。",
    DeprecationWarning,
    stacklevel=2
)

logger = logging.getLogger(__name__)

from .resonance_config import ResonanceConfig
from .resonance_data import ResonanceDataAccess, ResonanceDataService
from .resonance_calculator import LoveResonanceCalculator as NewLoveResonanceCalculator
from .resonance_service import (
    ResonanceAnalysisService,
    WeeklyAnalysisService,
    ResonanceServiceFacade
)


class LoveResonanceCalculator(NewLoveResonanceCalculator):
    def __init__(self, couple):
        super().__init__(couple)
        warnings.warn(
            "LoveResonanceCalculator 已重构，使用新的数据访问层和维度计算器。"
            "建议使用 utils.resonance_calculator.LoveResonanceCalculator 或 "
            "utils.resonance_service.ResonanceAnalysisService。",
            DeprecationWarning,
            stacklevel=2
        )
    
    def calculate_total_resonance(self, days=30):
        result = super().calculate_total_resonance(days)
        
        return {
            'total_score': result.total_score,
            'interaction_dimension': result.interaction_dimension,
            'emotion_dimension': result.emotion_dimension,
            'sharing_dimension': result.sharing_dimension,
            'timing_dimension': result.timing_dimension,
            'days_analyzed': result.days_analyzed
        }


def create_weekly_analysis(couple):
    warnings.warn(
        "create_weekly_analysis 函数已移至 utils.resonance_service.WeeklyAnalysisService。"
        "建议使用 WeeklyAnalysisService.create_weekly_analysis() 方法。",
        DeprecationWarning,
        stacklevel=2
    )
    
    service = WeeklyAnalysisService(couple)
    return service.create_weekly_analysis()


INTERACTION_WEIGHT = ResonanceConfig.dimension_weights.INTERACTION_WEIGHT
EMOTION_WEIGHT = ResonanceConfig.dimension_weights.EMOTION_WEIGHT
SHARING_WEIGHT = ResonanceConfig.dimension_weights.SHARING_WEIGHT
TIMING_WEIGHT = ResonanceConfig.dimension_weights.TIMING_WEIGHT


__all__ = [
    'LoveResonanceCalculator',
    'create_weekly_analysis',
    'INTERACTION_WEIGHT',
    'EMOTION_WEIGHT',
    'SHARING_WEIGHT',
    'TIMING_WEIGHT',
    'ResonanceConfig',
    'ResonanceDataAccess',
    'ResonanceDataService',
    'ResonanceAnalysisService',
    'WeeklyAnalysisService',
    'ResonanceServiceFacade',
]

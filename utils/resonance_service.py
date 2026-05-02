import logging
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Tuple

from django.utils import timezone

from apps.analysis.models import WeeklyAnalysis, LoveResonanceIndex
from .resonance_config import ResonanceConfig
from .resonance_data import ResonanceDataAccess, ResonanceDataService
from .resonance_calculator import LoveResonanceCalculator, ResonanceResult

logger = logging.getLogger(__name__)


class ResonanceAnalysisService:
    def __init__(self, couple):
        self.couple = couple
        self.calculator = LoveResonanceCalculator(couple)
        self.data_access = ResonanceDataAccess(couple)
        self.config = ResonanceConfig
    
    def calculate_resonance(self, days: Optional[int] = None) -> ResonanceResult:
        if days is None:
            days = self.config.analysis.DEFAULT_ANALYSIS_DAYS
        
        result = self.calculator.calculate_total_resonance(days)
        
        if not result.success:
            logger.warning(
                f"共鸣计算存在警告 - couple_id: {self.couple.id}, "
                f"error: {result.error_message}"
            )
        
        return result
    
    def get_resonance_result_dict(self, days: Optional[int] = None) -> Dict:
        result = self.calculate_resonance(days)
        
        return {
            'total_score': result.total_score,
            'interaction_dimension': result.interaction_dimension,
            'emotion_dimension': result.emotion_dimension,
            'sharing_dimension': result.sharing_dimension,
            'timing_dimension': result.timing_dimension,
            'days_analyzed': result.days_analyzed,
            'details': result.details,
            'success': result.success,
            'error_message': result.error_message
        }
    
    def get_resonance_level(self, score: float) -> str:
        return self.calculator.get_resonance_level(score)
    
    def calculate_trend(self, current_score: float, previous_score: Optional[float]) -> str:
        return self.calculator.calculate_trend(current_score, previous_score)
    
    def generate_suggestions(self, resonance_data: Dict) -> List[Dict]:
        return self.calculator.generate_suggestions(resonance_data)
    
    def generate_highlights(self, days: Optional[int] = None) -> List[Dict]:
        return self.calculator.generate_highlights(days)


class WeeklyAnalysisService:
    def __init__(self, couple):
        self.couple = couple
        self.analysis_service = ResonanceAnalysisService(couple)
        self.data_access = ResonanceDataAccess(couple)
        self.config = ResonanceConfig
    
    def get_week_dates(self, reference_date: Optional[date] = None) -> Tuple[date, date]:
        if reference_date is None:
            reference_date = timezone.now().date()
        
        end_date = reference_date
        start_date = end_date - timedelta(days=self.config.analysis.WEEKLY_ANALYSIS_DAYS - 1)
        
        return start_date, end_date
    
    def check_analysis_exists(self, start_date: date, end_date: date) -> bool:
        return WeeklyAnalysis.objects.filter(
            couple=self.couple,
            week_start=start_date,
            week_end=end_date
        ).exists()
    
    def create_weekly_analysis(self, reference_date: Optional[date] = None) -> WeeklyAnalysis:
        start_date, end_date = self.get_week_dates(reference_date)
        
        if self.check_analysis_exists(start_date, end_date):
            existing = WeeklyAnalysis.objects.filter(
                couple=self.couple,
                week_start=start_date,
                week_end=end_date
            ).first()
            logger.info(f"周分析已存在，返回已有数据 - couple_id: {self.couple.id}")
            return existing
        
        try:
            days_diff = (end_date - start_date).days + 1
            resonance_result = self.analysis_service.calculate_resonance(days_diff)
            
            weekly_stats = self.data_access.get_weekly_stats(start_date, end_date)
            
            highlights = self.analysis_service.generate_highlights(days_diff)
            
            resonance_dict = {
                'total_score': resonance_result.total_score,
                'interaction_dimension': resonance_result.interaction_dimension,
                'emotion_dimension': resonance_result.emotion_dimension,
                'sharing_dimension': resonance_result.sharing_dimension,
                'timing_dimension': resonance_result.timing_dimension,
            }
            suggestions = self.analysis_service.generate_suggestions(resonance_dict)
            
            analysis = WeeklyAnalysis.objects.create(
                couple=self.couple,
                week_start=start_date,
                week_end=end_date,
                
                interaction_frequency_score=resonance_result.interaction_dimension,
                emotion_sync_score=resonance_result.emotion_dimension,
                sharing_willingness_score=resonance_result.sharing_dimension,
                response_speed_score=resonance_result.timing_dimension,
                
                total_love_score=resonance_result.total_score,
                
                user1_diary_count=weekly_stats.user1_diary_count,
                user2_diary_count=weekly_stats.user2_diary_count,
                
                user1_emotion_count=weekly_stats.user1_emotion_count,
                user2_emotion_count=weekly_stats.user2_emotion_count,
                
                interaction_count=weekly_stats.interaction_count,
                
                highlights=highlights,
                suggestions=suggestions
            )
            
            logger.info(f"周分析创建成功 - couple_id: {self.couple.id}, analysis_id: {analysis.id}")
            
            self._create_resonance_index(
                resonance_result.total_score,
                resonance_result
            )
            
            return analysis
            
        except Exception as e:
            logger.exception(f"创建周分析失败 - couple_id: {self.couple.id}")
            raise RuntimeError(f"创建周分析失败: {str(e)}") from e
    
    def _create_resonance_index(
        self,
        total_score: float,
        resonance_result: ResonanceResult
    ) -> LoveResonanceIndex:
        try:
            previous_index = self.data_access.get_previous_resonance_index()
            previous_score = previous_index.resonance_score if previous_index else None
            
            resonance_level = self.analysis_service.get_resonance_level(total_score)
            trend = self.analysis_service.calculate_trend(total_score, previous_score)
            
            index = LoveResonanceIndex.objects.create(
                couple=self.couple,
                date=timezone.now().date(),
                
                resonance_score=total_score,
                resonance_level=resonance_level,
                
                interaction_dimension=resonance_result.interaction_dimension,
                emotion_dimension=resonance_result.emotion_dimension,
                sharing_dimension=resonance_result.sharing_dimension,
                timing_dimension=resonance_result.timing_dimension,
                
                trend=trend
            )
            
            logger.info(f"共鸣指数创建成功 - couple_id: {self.couple.id}, index_id: {index.id}")
            return index
            
        except Exception as e:
            logger.exception(f"创建共鸣指数失败 - couple_id: {self.couple.id}")
            raise RuntimeError(f"创建共鸣指数失败: {str(e)}") from e
    
    def claim_analysis(self, analysis_id, user) -> WeeklyAnalysis:
        try:
            analysis = WeeklyAnalysis.objects.get(
                id=analysis_id,
                couple=self.couple
            )
            
            if analysis.is_claimed:
                raise ValueError("该报告已被领取")
            
            analysis.is_claimed = True
            analysis.claimed_at = timezone.now()
            analysis.claimed_by = user
            analysis.save(update_fields=['is_claimed', 'claimed_at', 'claimed_by'])
            
            logger.info(f"报告领取成功 - analysis_id: {analysis_id}, user_id: {user.id}")
            return analysis
            
        except WeeklyAnalysis.DoesNotExist:
            raise ValueError("报告不存在")


class ResonanceServiceFacade:
    @staticmethod
    def create_weekly_analysis(couple) -> WeeklyAnalysis:
        service = WeeklyAnalysisService(couple)
        return service.create_weekly_analysis()
    
    @staticmethod
    def calculate_resonance(couple, days: Optional[int] = None) -> Dict:
        service = ResonanceAnalysisService(couple)
        return service.get_resonance_result_dict(days)
    
    @staticmethod
    def generate_suggestions(couple, resonance_data: Dict) -> List[Dict]:
        service = ResonanceAnalysisService(couple)
        return service.generate_suggestions(resonance_data)
    
    @staticmethod
    def generate_highlights(couple, days: Optional[int] = None) -> List[Dict]:
        service = ResonanceAnalysisService(couple)
        return service.generate_highlights(days)
    
    @staticmethod
    def get_previous_resonance_index(couple) -> Optional[LoveResonanceIndex]:
        data_access = ResonanceDataAccess(couple)
        return data_access.get_previous_resonance_index()
    
    @staticmethod
    def get_latest_weekly_analysis(couple) -> Optional[WeeklyAnalysis]:
        data_access = ResonanceDataAccess(couple)
        return data_access.get_latest_weekly_analysis()

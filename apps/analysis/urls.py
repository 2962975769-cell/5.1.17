from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    InteractionRecordViewSet, WeeklyAnalysisViewSet,
    LoveResonanceIndexViewSet, AnalysisReportViewSet,
    ComprehensiveAnalysisViewSet
)

router = DefaultRouter()
router.register(r'interactions', InteractionRecordViewSet, basename='interaction')
router.register(r'weekly', WeeklyAnalysisViewSet, basename='weekly-analysis')
router.register(r'resonance', LoveResonanceIndexViewSet, basename='resonance-index')
router.register(r'reports', AnalysisReportViewSet, basename='analysis-report')

app_name = 'analysis'

urlpatterns = [
    path('', include(router.urls)),
    
    path('weekly/latest/', 
         WeeklyAnalysisViewSet.as_view({'get': 'latest'}), 
         name='weekly-latest'),
    path('weekly/generate/', 
         WeeklyAnalysisViewSet.as_view({'post': 'generate'}), 
         name='weekly-generate'),
    path('weekly/<uuid:pk>/claim/', 
         WeeklyAnalysisViewSet.as_view({'post': 'claim'}), 
         name='weekly-claim'),
    
    path('resonance/latest/', 
         LoveResonanceIndexViewSet.as_view({'get': 'latest'}), 
         name='resonance-latest'),
    path('resonance/trend/', 
         LoveResonanceIndexViewSet.as_view({'get': 'trend'}), 
         name='resonance-trend'),
    
    path('comprehensive/overview/', 
         ComprehensiveAnalysisViewSet.as_view({'get': 'overview'}), 
         name='comprehensive-overview'),
    path('comprehensive/calculate/', 
         ComprehensiveAnalysisViewSet.as_view({'get': 'calculate'}), 
         name='comprehensive-calculate'),
]

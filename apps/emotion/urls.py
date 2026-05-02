from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    EmotionRecordViewSet, EmotionTagViewSet,
    DailyEmotionSummaryViewSet, EmotionSyncViewSet
)

router = DefaultRouter()
router.register(r'records', EmotionRecordViewSet, basename='emotion-record')
router.register(r'tags', EmotionTagViewSet, basename='emotion-tag')
router.register(r'summaries', DailyEmotionSummaryViewSet, basename='emotion-summary')
router.register(r'syncs', EmotionSyncViewSet, basename='emotion-sync')

app_name = 'emotion'

urlpatterns = [
    path('', include(router.urls)),
    
    path('records/today/', 
         EmotionRecordViewSet.as_view({'get': 'today'}), 
         name='emotion-today'),
    path('records/partner_today/', 
         EmotionRecordViewSet.as_view({'get': 'partner_today'}), 
         name='emotion-partner-today'),
    path('records/statistics/', 
         EmotionRecordViewSet.as_view({'get': 'statistics'}), 
         name='emotion-statistics'),
    
    path('syncs/latest/', 
         EmotionSyncViewSet.as_view({'get': 'latest'}), 
         name='emotion-sync-latest'),
]

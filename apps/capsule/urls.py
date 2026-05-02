from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import TimeCapsuleViewSet, CapsuleMediaViewSet, CapsuleRecipientViewSet

router = DefaultRouter()
router.register(r'capsules', TimeCapsuleViewSet, basename='time-capsule')
router.register(r'media', CapsuleMediaViewSet, basename='capsule-media')
router.register(r'recipients', CapsuleRecipientViewSet, basename='capsule-recipient')

app_name = 'capsule'

urlpatterns = [
    path('', include(router.urls)),
    
    path('locked/', TimeCapsuleViewSet.as_view({'get': 'locked'}), name='locked-capsules'),
    path('unlocked/', TimeCapsuleViewSet.as_view({'get': 'unlocked'}), name='unlocked-capsules'),
    path('my/', TimeCapsuleViewSet.as_view({'get': 'my_capsules'}), name='my-capsules'),
    path('received/', TimeCapsuleViewSet.as_view({'get': 'received_capsules'}), name='received-capsules'),
    
    path('capsules/<uuid:pk>/unlock/', 
         TimeCapsuleViewSet.as_view({'post': 'unlock'}), 
         name='unlock-capsule'),
    path('capsules/<uuid:pk>/mark_read/', 
         TimeCapsuleViewSet.as_view({'post': 'mark_read'}), 
         name='mark-capsule-read'),
]

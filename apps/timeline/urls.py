from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import TimelineEventViewSet, MilestoneViewSet, TimelineMediaViewSet, TimelineCommentViewSet

router = DefaultRouter()
router.register(r'events', TimelineEventViewSet, basename='timeline-event')
router.register(r'milestones', MilestoneViewSet, basename='milestone')
router.register(r'media', TimelineMediaViewSet, basename='timeline-media')
router.register(r'comments', TimelineCommentViewSet, basename='timeline-comment')

app_name = 'timeline'

urlpatterns = [
    path('', include(router.urls)),
    
    path('events/pinned/', 
         TimelineEventViewSet.as_view({'get': 'pinned'}), 
         name='timeline-pinned'),
    path('events/milestones/', 
         TimelineEventViewSet.as_view({'get': 'milestones'}), 
         name='timeline-milestones'),
    path('events/calendar/', 
         TimelineEventViewSet.as_view({'get': 'calendar'}), 
         name='timeline-calendar'),
    
    path('events/<uuid:pk>/comments/', 
         TimelineEventViewSet.as_view({'post': 'add_comment'}), 
         name='timeline-add-comment'),
    path('events/<uuid:pk>/comments/<uuid:comment_pk>/', 
         TimelineEventViewSet.as_view({'delete': 'delete_comment'}), 
         name='timeline-delete-comment'),
    
    path('events/<uuid:pk>/reactions/', 
         TimelineEventViewSet.as_view({'post': 'add_reaction'}), 
         name='timeline-add-reaction'),
    
    path('events/<uuid:pk>/toggle_pin/', 
         TimelineEventViewSet.as_view({'post': 'toggle_pin'}), 
         name='timeline-toggle-pin'),
]

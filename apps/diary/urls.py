from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import DiaryEntryViewSet, MediaContentViewSet, CommentViewSet, ReactionViewSet

router = DefaultRouter()
router.register(r'entries', DiaryEntryViewSet, basename='diary-entry')
router.register(r'media', MediaContentViewSet, basename='media-content')
router.register(r'comments', CommentViewSet, basename='comment')
router.register(r'reactions', ReactionViewSet, basename='reaction')

app_name = 'diary'

urlpatterns = [
    path('', include(router.urls)),
    
    path('today/', DiaryEntryViewSet.as_view({'get': 'today'}), name='diary-today'),
    path('calendar/', DiaryEntryViewSet.as_view({'get': 'calendar'}), name='diary-calendar'),
    
    path('entries/<uuid:pk>/media/', 
         DiaryEntryViewSet.as_view({'post': 'add_media'}), 
         name='diary-add-media'),
    path('entries/<uuid:pk>/media/<uuid:media_pk>/', 
         DiaryEntryViewSet.as_view({'delete': 'remove_media'}), 
         name='diary-remove-media'),
    
    path('entries/<uuid:pk>/comments/', 
         DiaryEntryViewSet.as_view({'post': 'add_comment'}), 
         name='diary-add-comment'),
    path('entries/<uuid:pk>/comments/<uuid:comment_pk>/', 
         DiaryEntryViewSet.as_view({'delete': 'delete_comment'}), 
         name='diary-delete-comment'),
    
    path('entries/<uuid:pk>/reactions/', 
         DiaryEntryViewSet.as_view({'post': 'add_reaction'}), 
         name='diary-add-reaction'),
]

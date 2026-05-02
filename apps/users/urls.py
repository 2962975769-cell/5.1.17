from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import UserViewSet, CoupleViewSet

router = DefaultRouter()
router.register(r'users', UserViewSet, basename='user')
router.register(r'couples', CoupleViewSet, basename='couple')

app_name = 'users'

urlpatterns = [
    path('', include(router.urls)),
    
    path('register/', UserViewSet.as_view({'post': 'register'}), name='register'),
    path('login/', UserViewSet.as_view({'post': 'login'}), name='login'),
    path('profile/', UserViewSet.as_view({'get': 'profile'}), name='profile'),
    path('profile/update/', UserViewSet.as_view({'patch': 'update_profile'}), name='update_profile'),
    path('search/', UserViewSet.as_view({'get': 'search'}), name='user_search'),
    
    path('couple/me/', CoupleViewSet.as_view({'get': 'my_couple'}), name='my_couple'),
    path('couple/invite/', CoupleViewSet.as_view({'post': 'create_invitation'}), name='create_invitation'),
    path('couple/accept/', CoupleViewSet.as_view({'post': 'accept_invitation'}), name='accept_invitation'),
    path('couple/invitations/', CoupleViewSet.as_view({'get': 'my_invitations'}), name='my_invitations'),
    path('couple/decline/', CoupleViewSet.as_view({'post': 'decline_invitation'}), name='decline_invitation'),
    path('couple/cancel/', CoupleViewSet.as_view({'post': 'cancel_invitation'}), name='cancel_invitation'),
    path('couple/update/', CoupleViewSet.as_view({'patch': 'update_relationship'}), name='update_relationship'),
    path('couple/breakup/', CoupleViewSet.as_view({'post': 'breakup'}), name='breakup'),
]

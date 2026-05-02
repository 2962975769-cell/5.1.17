from rest_framework import viewsets, status, permissions, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.db.models import Q
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone

from .models import TimeCapsule, CapsuleMedia, CapsuleRecipient
from .serializers import (
    TimeCapsuleSerializer, TimeCapsuleCreateSerializer,
    CapsuleMediaSerializer, CapsuleRecipientSerializer
)
from utils.permissions import IsCapsuleOwnerOrRecipient, CapsuleUnlockedPermission


class TimeCapsuleViewSet(viewsets.ModelViewSet):
    queryset = TimeCapsule.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['capsule_type', 'is_unlocked']
    search_fields = ['title', 'description']
    ordering_fields = ['unlock_date', 'created_at']
    ordering = ['-created_at']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return TimeCapsuleCreateSerializer
        return TimeCapsuleSerializer
    
    def get_permissions(self):
        if self.action in ['retrieve', 'list']:
            return [permissions.IsAuthenticated(), IsCapsuleOwnerOrRecipient()]
        elif self.action in ['update', 'partial_update', 'destroy']:
            return [permissions.IsAuthenticated(), IsCapsuleOwnerOrRecipient()]
        return super().get_permissions()
    
    def get_queryset(self):
        user = self.request.user
        if not user.is_couple:
            return TimeCapsule.objects.filter(user=user)
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        queryset = TimeCapsule.objects.filter(
            Q(user=user) | 
            Q(couple=user.couple_as_user1 if hasattr(user, 'couple_as_user1') else None) |
            Q(couple=user.couple_as_user2 if hasattr(user, 'couple_as_user2') else None) |
            Q(recipients__user=user)
        ).distinct()
        
        is_unlocked = self.request.query_params.get('is_unlocked')
        if is_unlocked is not None:
            if is_unlocked.lower() == 'true':
                queryset = queryset.filter(is_unlocked=True)
            elif is_unlocked.lower() == 'false':
                queryset = queryset.filter(is_unlocked=False)
        
        return queryset
    
    def perform_create(self, serializer):
        user = self.request.user
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        serializer.save(user=user, couple=couple)
    
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        
        instance.check_unlock()
        
        if not instance.is_unlocked and instance.user != request.user:
            return Response(
                {
                    'detail': '此胶囊尚未解锁',
                    'days_until_unlock': instance.get_days_until_unlock(),
                    'unlock_date': instance.unlock_date
                },
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = self.get_serializer(instance)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def locked(self, request):
        user = request.user
        queryset = self.get_queryset().filter(is_unlocked=False)
        queryset = queryset.order_by('unlock_date')
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def unlocked(self, request):
        user = request.user
        queryset = self.get_queryset().filter(is_unlocked=True)
        queryset = queryset.order_by('-unlocked_at')
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def my_capsules(self, request):
        user = request.user
        queryset = TimeCapsule.objects.filter(user=user)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def received_capsules(self, request):
        user = request.user
        queryset = TimeCapsule.objects.filter(recipients__user=user)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def unlock(self, request, pk=None):
        capsule = self.get_object()
        
        if capsule.is_unlocked:
            return Response({'detail': '此胶囊已解锁'})
        
        if timezone.now() < capsule.unlock_date:
            return Response(
                {
                    'detail': '解锁时间未到',
                    'days_until_unlock': capsule.get_days_until_unlock()
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        capsule.is_unlocked = True
        capsule.unlocked_at = timezone.now()
        capsule.save(update_fields=['is_unlocked', 'unlocked_at'])
        
        recipients = CapsuleRecipient.objects.filter(capsule=capsule, user=request.user)
        for recipient in recipients:
            if not recipient.has_read:
                recipient.has_read = True
                recipient.read_at = timezone.now()
                recipient.save(update_fields=['has_read', 'read_at'])
        
        serializer = self.get_serializer(capsule)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        capsule = self.get_object()
        
        if not capsule.is_unlocked:
            return Response(
                {'detail': '此胶囊尚未解锁'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        recipient = get_object_or_404(
            CapsuleRecipient, capsule=capsule, user=request.user
        )
        
        if not recipient.has_read:
            recipient.has_read = True
            recipient.read_at = timezone.now()
            recipient.save(update_fields=['has_read', 'read_at'])
        
        return Response({'status': 'success'})


class CapsuleMediaViewSet(viewsets.ModelViewSet):
    queryset = CapsuleMedia.objects.all()
    serializer_class = CapsuleMediaSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        return CapsuleMedia.objects.filter(
            Q(capsule__user=user) |
            Q(capsule__recipients__user=user)
        ).distinct()


class CapsuleRecipientViewSet(viewsets.ModelViewSet):
    queryset = CapsuleRecipient.objects.all()
    serializer_class = CapsuleRecipientSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        return CapsuleRecipient.objects.filter(
            Q(user=user) | Q(capsule__user=user)
        )

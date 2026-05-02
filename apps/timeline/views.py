from rest_framework import viewsets, status, permissions, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone

from .models import TimelineEvent, TimelineMedia, TimelineComment, TimelineReaction, Milestone
from .serializers import (
    TimelineEventSerializer, TimelineEventCreateSerializer,
    TimelineMediaSerializer, TimelineCommentSerializer,
    TimelineReactionSerializer, MilestoneSerializer
)
from utils.permissions import IsCoupleMember
from apps.analysis.models import InteractionRecord


class TimelineEventViewSet(viewsets.ModelViewSet):
    queryset = TimelineEvent.objects.all()
    permission_classes = [permissions.IsAuthenticated, IsCoupleMember]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['category', 'importance', 'is_pinned']
    search_fields = ['title', 'description', 'tags', 'location']
    ordering_fields = ['event_date', 'created_at', 'importance']
    ordering = ['-is_pinned', '-event_date', '-created_at']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return TimelineEventCreateSerializer
        return TimelineEventSerializer
    
    def get_queryset(self):
        user = self.request.user
        if not user.is_couple:
            return TimelineEvent.objects.none()
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        queryset = TimelineEvent.objects.filter(couple=couple)
        
        category = self.request.query_params.get('category')
        if category:
            queryset = queryset.filter(category=category)
        
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')
        if start_date:
            queryset = queryset.filter(event_date__gte=start_date)
        if end_date:
            queryset = queryset.filter(event_date__lte=end_date)
        
        importance = self.request.query_params.get('importance')
        if importance:
            queryset = queryset.filter(importance=int(importance))
        
        year = self.request.query_params.get('year')
        month = self.request.query_params.get('month')
        if year and month:
            queryset = queryset.filter(event_date__year=year, event_date__month=month)
        
        return queryset
    
    def perform_create(self, serializer):
        user = self.request.user
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        event = serializer.save(created_by=user, couple=couple)
        
        partner = couple.get_partner(user) if couple else None
        if partner:
            InteractionRecord.objects.create(
                couple=couple,
                user=user,
                partner=partner,
                interaction_type='view_timeline',
                target_type='timeline_event',
                target_id=event.id
            )
    
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        
        user = request.user
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        if couple and instance.created_by != user:
            partner = couple.get_partner(user)
            if partner:
                InteractionRecord.objects.create(
                    couple=couple,
                    user=user,
                    partner=instance.created_by,
                    interaction_type='view_timeline',
                    target_type='timeline_event',
                    target_id=instance.id
                )
        
        serializer = self.get_serializer(instance)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def add_comment(self, request, pk=None):
        event = self.get_object()
        user = request.user
        
        comment = TimelineComment.objects.create(
            event=event,
            user=user,
            content=request.data.get('content', '')
        )
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        if couple and event.created_by != user:
            InteractionRecord.objects.create(
                couple=couple,
                user=user,
                partner=event.created_by,
                interaction_type='comment_timeline',
                target_type='timeline_event',
                target_id=event.id
            )
        
        return Response(
            TimelineCommentSerializer(comment).data,
            status=status.HTTP_201_CREATED
        )
    
    @action(detail=True, methods=['delete'])
    def delete_comment(self, request, pk=None, comment_pk=None):
        event = self.get_object()
        comment = get_object_or_404(TimelineComment, id=comment_pk, event=event)
        
        if comment.user != request.user:
            return Response(
                {'detail': '您没有权限删除此评论'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        comment.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    
    @action(detail=True, methods=['post'])
    def add_reaction(self, request, pk=None):
        event = self.get_object()
        user = request.user
        
        reaction_type = request.data.get('reaction_type')
        
        if not reaction_type:
            return Response(
                {'detail': '请提供反应类型'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        existing = TimelineReaction.objects.filter(
            event=event, user=user, reaction_type=reaction_type
        ).first()
        
        if existing:
            existing.delete()
            return Response({'status': 'removed', 'reaction_type': reaction_type})
        
        reaction = TimelineReaction.objects.create(
            event=event,
            user=user,
            reaction_type=reaction_type
        )
        
        return Response(
            TimelineReactionSerializer(reaction).data,
            status=status.HTTP_201_CREATED
        )
    
    @action(detail=True, methods=['post'])
    def toggle_pin(self, request, pk=None):
        event = self.get_object()
        event.is_pinned = not event.is_pinned
        event.save(update_fields=['is_pinned'])
        return Response({'is_pinned': event.is_pinned})
    
    @action(detail=False, methods=['get'])
    def pinned(self, request):
        user = request.user
        if not user.is_couple:
            return Response([])
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        events = TimelineEvent.objects.filter(
            couple=couple,
            is_pinned=True
        ).order_by('-created_at')
        
        serializer = self.get_serializer(events, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def milestones(self, request):
        user = request.user
        if not user.is_couple:
            return Response([])
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        milestones = Milestone.objects.filter(
            couple=couple
        ).order_by('-date')
        
        serializer = MilestoneSerializer(milestones, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def calendar(self, request):
        user = request.user
        
        if not user.is_couple:
            return Response([])
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        year = request.query_params.get('year')
        month = request.query_params.get('month')
        
        queryset = TimelineEvent.objects.filter(couple=couple)
        
        if year and month:
            queryset = queryset.filter(event_date__year=year, event_date__month=month)
        
        dates = queryset.values('event_date__date').distinct()
        return Response([{'date': d['event_date__date']} for d in dates])


class MilestoneViewSet(viewsets.ModelViewSet):
    queryset = Milestone.objects.all()
    serializer_class = MilestoneSerializer
    permission_classes = [permissions.IsAuthenticated, IsCoupleMember]
    
    def get_queryset(self):
        user = self.request.user
        if not user.is_couple:
            return Milestone.objects.none()
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        return Milestone.objects.filter(couple=couple).order_by('-date')
    
    def perform_create(self, serializer):
        user = self.request.user
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        serializer.save(couple=couple)


class TimelineMediaViewSet(viewsets.ModelViewSet):
    queryset = TimelineMedia.objects.all()
    serializer_class = TimelineMediaSerializer
    permission_classes = [permissions.IsAuthenticated, IsCoupleMember]
    
    def get_queryset(self):
        user = self.request.user
        if not user.is_couple:
            return TimelineMedia.objects.none()
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        return TimelineMedia.objects.filter(event__couple=couple)


class TimelineCommentViewSet(viewsets.ModelViewSet):
    queryset = TimelineComment.objects.all()
    serializer_class = TimelineCommentSerializer
    permission_classes = [permissions.IsAuthenticated, IsCoupleMember]
    
    def get_queryset(self):
        user = self.request.user
        if not user.is_couple:
            return TimelineComment.objects.none()
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        return TimelineComment.objects.filter(event__couple=couple)

from rest_framework import viewsets, status, permissions, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.db.models import Q
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone

from .models import DiaryEntry, MediaContent, Location, Comment, Reaction
from .serializers import (
    DiaryEntrySerializer, DiaryEntryCreateSerializer, DiaryEntryUpdateSerializer,
    MediaContentSerializer, MediaContentCreateSerializer,
    LocationSerializer, CommentSerializer,
    ReactionSerializer, ReactionCreateSerializer
)
from utils.permissions import IsCoupleMember, IsCoupleOwnerOrMember
from apps.analysis.models import InteractionRecord


class DiaryEntryViewSet(viewsets.ModelViewSet):
    queryset = DiaryEntry.objects.all()
    permission_classes = [permissions.IsAuthenticated, IsCoupleMember, IsCoupleOwnerOrMember]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['emotion', 'weather', 'is_shared', 'is_collaborative']
    search_fields = ['title', 'content', 'mood_tags']
    ordering_fields = ['entry_date', 'created_at', 'emotion_intensity']
    ordering = ['-entry_date', '-created_at']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return DiaryEntryCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return DiaryEntryUpdateSerializer
        return DiaryEntrySerializer
    
    def get_queryset(self):
        user = self.request.user
        if not user.is_couple:
            return DiaryEntry.objects.none()
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        if not couple:
            return DiaryEntry.objects.none()
        
        queryset = DiaryEntry.objects.filter(
            Q(couple=couple) & (Q(is_shared=True) | Q(user=user))
        )
        
        emotion = self.request.query_params.get('emotion')
        if emotion:
            queryset = queryset.filter(emotion=emotion)
        
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')
        if start_date:
            queryset = queryset.filter(entry_date__gte=start_date)
        if end_date:
            queryset = queryset.filter(entry_date__lte=end_date)
        
        user_filter = self.request.query_params.get('user')
        if user_filter:
            if user_filter == 'me':
                queryset = queryset.filter(user=user)
            elif user_filter == 'partner':
                partner = couple.get_partner(user)
                queryset = queryset.filter(user=partner)
        
        return queryset
    
    def perform_create(self, serializer):
        user = self.request.user
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        entry = serializer.save(user=user, couple=couple, last_edited_by=user)
        
        partner = couple.get_partner(user)
        if partner:
            InteractionRecord.objects.create(
                couple=couple,
                user=user,
                partner=partner,
                interaction_type='create_diary',
                target_type='diary_entry',
                target_id=entry.id
            )
    
    def perform_update(self, serializer):
        user = self.request.user
        entry = serializer.save(last_edited_by=user)
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        partner = couple.get_partner(user) if couple else None
        if partner:
            InteractionRecord.objects.create(
                couple=couple,
                user=user,
                partner=partner,
                interaction_type='view_diary',
                target_type='diary_entry',
                target_id=entry.id
            )
    
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        
        user = request.user
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        if couple and instance.user != user:
            InteractionRecord.objects.create(
                couple=couple,
                user=user,
                partner=instance.user,
                interaction_type='view_diary',
                target_type='diary_entry',
                target_id=instance.id
            )
        
        serializer = self.get_serializer(instance)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def add_media(self, request, pk=None):
        entry = self.get_object()
        serializer = MediaContentCreateSerializer(data=request.data)
        
        if serializer.is_valid():
            media = MediaContent.objects.create(
                diary_entry=entry,
                **serializer.validated_data
            )
            return Response(
                MediaContentSerializer(media, context={'request': request}).data,
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['delete'])
    def remove_media(self, request, pk=None, media_pk=None):
        entry = self.get_object()
        media = get_object_or_404(MediaContent, id=media_pk, diary_entry=entry)
        media.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    
    @action(detail=True, methods=['post'])
    def add_comment(self, request, pk=None):
        entry = self.get_object()
        user = request.user
        
        comment = Comment.objects.create(
            diary_entry=entry,
            user=user,
            content=request.data.get('content', '')
        )
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        if couple and entry.user != user:
            InteractionRecord.objects.create(
                couple=couple,
                user=user,
                partner=entry.user,
                interaction_type='comment_diary',
                target_type='diary_entry',
                target_id=entry.id
            )
        
        return Response(
            CommentSerializer(comment).data,
            status=status.HTTP_201_CREATED
        )
    
    @action(detail=True, methods=['delete'])
    def delete_comment(self, request, pk=None, comment_pk=None):
        entry = self.get_object()
        comment = get_object_or_404(Comment, id=comment_pk, diary_entry=entry)
        
        if comment.user != request.user:
            return Response(
                {'detail': '您没有权限删除此评论'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        comment.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    
    @action(detail=True, methods=['post'])
    def add_reaction(self, request, pk=None):
        entry = self.get_object()
        user = request.user
        
        serializer = ReactionCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        reaction_type = serializer.validated_data['reaction_type']
        
        existing = Reaction.objects.filter(
            diary_entry=entry, user=user, reaction_type=reaction_type
        ).first()
        
        if existing:
            existing.delete()
            return Response({'status': 'removed', 'reaction_type': reaction_type})
        
        reaction = Reaction.objects.create(
            diary_entry=entry,
            user=user,
            reaction_type=reaction_type
        )
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        if couple and entry.user != user:
            InteractionRecord.objects.create(
                couple=couple,
                user=user,
                partner=entry.user,
                interaction_type='reaction_diary',
                target_type='diary_entry',
                target_id=entry.id
            )
        
        return Response(
            ReactionSerializer(reaction).data,
            status=status.HTTP_201_CREATED
        )
    
    @action(detail=False, methods=['get'])
    def today(self, request):
        today = timezone.now().date()
        user = request.user
        
        if not user.is_couple:
            return Response([])
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        entries = DiaryEntry.objects.filter(
            couple=couple,
            entry_date__date=today,
            is_shared=True
        ) | DiaryEntry.objects.filter(
            couple=couple,
            entry_date__date=today,
            user=user
        )
        
        entries = entries.distinct().order_by('-entry_date')
        return Response(DiaryEntrySerializer(entries, many=True, context={'request': request}).data)
    
    @action(detail=False, methods=['get'])
    def calendar(self, request):
        user = request.user
        
        if not user.is_couple:
            return Response([])
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        year = request.query_params.get('year')
        month = request.query_params.get('month')
        
        queryset = DiaryEntry.objects.filter(
            couple=couple,
            is_shared=True
        ) | DiaryEntry.objects.filter(
            couple=couple,
            user=user
        )
        
        if year and month:
            queryset = queryset.filter(entry_date__year=year, entry_date__month=month)
        
        dates = queryset.values('entry_date__date').distinct()
        return Response([{'date': d['entry_date__date']} for d in dates])


class MediaContentViewSet(viewsets.ModelViewSet):
    queryset = MediaContent.objects.all()
    serializer_class = MediaContentSerializer
    permission_classes = [permissions.IsAuthenticated, IsCoupleMember]
    
    def get_queryset(self):
        user = self.request.user
        if not user.is_couple:
            return MediaContent.objects.none()
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        return MediaContent.objects.filter(
            diary_entry__couple=couple
        )


class CommentViewSet(viewsets.ModelViewSet):
    queryset = Comment.objects.all()
    serializer_class = CommentSerializer
    permission_classes = [permissions.IsAuthenticated, IsCoupleMember]
    
    def get_queryset(self):
        user = self.request.user
        if not user.is_couple:
            return Comment.objects.none()
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        return Comment.objects.filter(
            diary_entry__couple=couple
        )


class ReactionViewSet(viewsets.ModelViewSet):
    queryset = Reaction.objects.all()
    serializer_class = ReactionSerializer
    permission_classes = [permissions.IsAuthenticated, IsCoupleMember]
    
    def get_queryset(self):
        user = self.request.user
        if not user.is_couple:
            return Reaction.objects.none()
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        return Reaction.objects.filter(
            diary_entry__couple=couple
        )

from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import TimelineEvent, TimelineMedia, TimelineComment, TimelineReaction, Milestone
from apps.users.serializers import UserSerializer

User = get_user_model()


class TimelineMediaSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()
    thumbnail_url = serializers.SerializerMethodField()
    
    class Meta:
        model = TimelineMedia
        fields = [
            'id', 'media_type', 'file', 'file_url', 'thumbnail',
            'thumbnail_url', 'caption', 'order'
        ]
        read_only_fields = ['id', 'file_url', 'thumbnail_url']
    
    def get_file_url(self, obj):
        if obj.file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.file.url)
            return obj.file.url
        return None
    
    def get_thumbnail_url(self, obj):
        if obj.thumbnail:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.thumbnail.url)
            return obj.thumbnail.url
        return None


class TimelineCommentSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = TimelineComment
        fields = ['id', 'user', 'content', 'created_at', 'updated_at']
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']


class TimelineReactionSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    reaction_display = serializers.SerializerMethodField()
    
    class Meta:
        model = TimelineReaction
        fields = ['id', 'user', 'reaction_type', 'reaction_display', 'created_at']
        read_only_fields = ['id', 'user', 'created_at']
    
    def get_reaction_display(self, obj):
        return obj.get_reaction_type_display()


class MilestoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Milestone
        fields = [
            'id', 'title', 'description', 'date', 'icon', 'color',
            'is_anniversary', 'anniversary_years',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class TimelineEventSerializer(serializers.ModelSerializer):
    created_by = UserSerializer(read_only=True)
    media_contents = TimelineMediaSerializer(many=True, read_only=True)
    comments = TimelineCommentSerializer(many=True, read_only=True)
    reactions = TimelineReactionSerializer(many=True, read_only=True)
    category_display = serializers.SerializerMethodField()
    importance_display = serializers.SerializerMethodField()
    media_count = serializers.SerializerMethodField()
    
    class Meta:
        model = TimelineEvent
        fields = [
            'id', 'created_by', 'title', 'description',
            'category', 'category_display', 'importance', 'importance_display',
            'event_date', 'location', 'latitude', 'longitude',
            'tags', 'is_pinned', 'media_count',
            'media_contents', 'comments', 'reactions',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at', 'media_count']
    
    def get_category_display(self, obj):
        return obj.get_category_display()
    
    def get_importance_display(self, obj):
        return obj.get_importance_display()
    
    def get_media_count(self, obj):
        return obj.get_media_count()


class TimelineEventCreateSerializer(serializers.ModelSerializer):
    media_files = serializers.ListField(
        child=serializers.FileField(),
        required=False,
        write_only=True
    )
    media_types = serializers.ListField(
        child=serializers.ChoiceField(choices=TimelineMedia.MEDIA_TYPES),
        required=False,
        write_only=True
    )
    media_captions = serializers.ListField(
        child=serializers.CharField(allow_blank=True),
        required=False,
        write_only=True
    )
    
    class Meta:
        model = TimelineEvent
        fields = [
            'title', 'description', 'category', 'importance',
            'event_date', 'location', 'latitude', 'longitude',
            'tags', 'is_pinned',
            'media_files', 'media_types', 'media_captions'
        ]
    
    def create(self, validated_data):
        user = self.context['request'].user
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        media_files = validated_data.pop('media_files', [])
        media_types = validated_data.pop('media_types', [])
        media_captions = validated_data.pop('media_captions', [])
        
        event = TimelineEvent.objects.create(
            created_by=user,
            couple=couple,
            **validated_data
        )
        
        for i, media_file in enumerate(media_files):
            media_type = media_types[i] if i < len(media_types) else 'image'
            caption = media_captions[i] if i < len(media_captions) else ''
            
            TimelineMedia.objects.create(
                event=event,
                media_type=media_type,
                file=media_file,
                caption=caption,
                order=i
            )
        
        return event

from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.utils import timezone
import os

from .models import DiaryEntry, MediaContent, Location, Comment, Reaction
from apps.users.serializers import UserSerializer

User = get_user_model()


class LocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Location
        fields = [
            'id', 'latitude', 'longitude', 'address', 
            'city', 'country', 'place_name'
        ]
        read_only_fields = ['id']


class MediaContentSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()
    thumbnail_url = serializers.SerializerMethodField()
    
    class Meta:
        model = MediaContent
        fields = [
            'id', 'media_type', 'file', 'file_url', 'thumbnail', 
            'thumbnail_url', 'description', 'order'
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


class CommentSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = Comment
        fields = ['id', 'user', 'content', 'created_at', 'updated_at']
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']


class ReactionSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    reaction_display = serializers.SerializerMethodField()
    
    class Meta:
        model = Reaction
        fields = ['id', 'user', 'reaction_type', 'reaction_display', 'created_at']
        read_only_fields = ['id', 'user', 'created_at']
    
    def get_reaction_display(self, obj):
        return obj.get_reaction_type_display()


class ReactionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Reaction
        fields = ['reaction_type']


class DiaryEntrySerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    last_edited_by = UserSerializer(read_only=True)
    media_contents = MediaContentSerializer(many=True, read_only=True)
    location = LocationSerializer(required=False, allow_null=True)
    comments = CommentSerializer(many=True, read_only=True)
    reactions = ReactionSerializer(many=True, read_only=True)
    emotion_display = serializers.SerializerMethodField()
    weather_display = serializers.SerializerMethodField()
    
    class Meta:
        model = DiaryEntry
        fields = [
            'id', 'user', 'title', 'content', 'emotion', 'emotion_display',
            'emotion_intensity', 'weather', 'weather_display', 'mood_tags',
            'is_collaborative', 'is_shared', 'is_encrypted', 'entry_date',
            'location', 'media_contents', 'comments', 'reactions',
            'last_edited_by', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'user', 'last_edited_by', 'created_at', 'updated_at',
            'media_contents', 'comments', 'reactions'
        ]
    
    def get_emotion_display(self, obj):
        return obj.get_emotion_display()
    
    def get_weather_display(self, obj):
        return obj.get_weather_display() if obj.weather else None


class DiaryEntryCreateSerializer(serializers.ModelSerializer):
    location = LocationSerializer(required=False, allow_null=True)
    media_files = serializers.ListField(
        child=serializers.FileField(),
        required=False,
        write_only=True
    )
    media_types = serializers.ListField(
        child=serializers.ChoiceField(choices=MediaContent.MEDIA_TYPES),
        required=False,
        write_only=True
    )
    media_descriptions = serializers.ListField(
        child=serializers.CharField(allow_blank=True),
        required=False,
        write_only=True
    )
    
    class Meta:
        model = DiaryEntry
        fields = [
            'title', 'content', 'emotion', 'emotion_intensity',
            'weather', 'mood_tags', 'is_collaborative', 'is_shared',
            'is_encrypted', 'entry_date', 'location',
            'media_files', 'media_types', 'media_descriptions'
        ]
    
    def create(self, validated_data):
        user = self.context['request'].user
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        location_data = validated_data.pop('location', None)
        media_files = validated_data.pop('media_files', [])
        media_types = validated_data.pop('media_types', [])
        media_descriptions = validated_data.pop('media_descriptions', [])
        
        entry = DiaryEntry.objects.create(
            user=user,
            couple=couple,
            last_edited_by=user,
            **validated_data
        )
        
        if location_data:
            Location.objects.create(diary_entry=entry, **location_data)
        
        for i, media_file in enumerate(media_files):
            media_type = media_types[i] if i < len(media_types) else 'image'
            description = media_descriptions[i] if i < len(media_descriptions) else ''
            
            MediaContent.objects.create(
                diary_entry=entry,
                media_type=media_type,
                file=media_file,
                description=description,
                order=i
            )
        
        return entry


class DiaryEntryUpdateSerializer(serializers.ModelSerializer):
    location = LocationSerializer(required=False, allow_null=True)
    
    class Meta:
        model = DiaryEntry
        fields = [
            'title', 'content', 'emotion', 'emotion_intensity',
            'weather', 'mood_tags', 'is_collaborative', 'is_shared',
            'is_encrypted', 'entry_date', 'location'
        ]
    
    def update(self, instance, validated_data):
        user = self.context['request'].user
        location_data = validated_data.pop('location', None)
        
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.last_edited_by = user
        instance.save()
        
        if location_data is not None:
            if hasattr(instance, 'location'):
                location = instance.location
                for attr, value in location_data.items():
                    setattr(location, attr, value)
                location.save()
            else:
                Location.objects.create(diary_entry=instance, **location_data)
        
        return instance


class MediaContentCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = MediaContent
        fields = ['media_type', 'file', 'description', 'order']

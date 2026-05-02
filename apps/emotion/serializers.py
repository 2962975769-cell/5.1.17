from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import EmotionRecord, EmotionTag, DailyEmotionSummary, EmotionSync
from apps.users.serializers import UserSerializer

User = get_user_model()


class EmotionTagSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmotionTag
        fields = ['id', 'name', 'color', 'icon']
        read_only_fields = ['id']


class EmotionRecordSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    emotion_display = serializers.SerializerMethodField()
    energy_level_display = serializers.SerializerMethodField()
    sentiment_score = serializers.SerializerMethodField()
    
    class Meta:
        model = EmotionRecord
        fields = [
            'id', 'user', 'emotion_type', 'emotion_display',
            'emotion_intensity', 'energy_level', 'energy_level_display',
            'note', 'triggers', 'is_shared',
            'sentiment_score', 'record_time', 'created_at'
        ]
        read_only_fields = ['id', 'user', 'created_at']
    
    def get_emotion_display(self, obj):
        return obj.get_emotion_type_display()
    
    def get_energy_level_display(self, obj):
        return obj.get_energy_level_display()
    
    def get_sentiment_score(self, obj):
        return obj.get_sentiment_score()


class EmotionRecordCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmotionRecord
        fields = [
            'emotion_type', 'emotion_intensity', 'energy_level',
            'note', 'triggers', 'is_shared', 'record_time'
        ]
    
    def validate_emotion_intensity(self, value):
        if value < 1 or value > 10:
            raise serializers.ValidationError('情绪强度必须在1-10之间')
        return value


class DailyEmotionSummarySerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    dominant_emotion_display = serializers.SerializerMethodField()
    
    class Meta:
        model = DailyEmotionSummary
        fields = [
            'id', 'user', 'date', 'dominant_emotion', 'dominant_emotion_display',
            'average_intensity', 'sentiment_score', 'record_count',
            'most_common_triggers', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']
    
    def get_dominant_emotion_display(self, obj):
        return obj.get_dominant_emotion_display()


class EmotionSyncSerializer(serializers.ModelSerializer):
    user1_emotion_display = serializers.SerializerMethodField()
    user2_emotion_display = serializers.SerializerMethodField()
    
    class Meta:
        model = EmotionSync
        fields = [
            'id', 'date', 'user1_emotion', 'user1_emotion_display',
            'user2_emotion', 'user2_emotion_display',
            'user1_intensity', 'user2_intensity',
            'sync_score', 'is_emotion_match', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']
    
    def get_user1_emotion_display(self, obj):
        return obj.get_user1_emotion_display()
    
    def get_user2_emotion_display(self, obj):
        return obj.get_user2_emotion_display()


class EmotionStatisticsSerializer(serializers.Serializer):
    total_records = serializers.IntegerField()
    period_days = serializers.IntegerField()
    
    emotion_distribution = serializers.DictField(
        child=serializers.IntegerField()
    )
    average_intensity = serializers.FloatField()
    average_sentiment = serializers.FloatField()
    
    dominant_emotion = serializers.CharField(allow_null=True)
    dominant_emotion_count = serializers.IntegerField()
    
    common_triggers = serializers.ListField(
        child=serializers.CharField()
    )

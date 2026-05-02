from rest_framework import serializers
from django.contrib.auth import get_user_model

from .models import InteractionRecord, WeeklyAnalysis, LoveResonanceIndex, AnalysisReport

User = get_user_model()


class InteractionRecordSerializer(serializers.ModelSerializer):
    interaction_type_display = serializers.SerializerMethodField()
    
    class Meta:
        model = InteractionRecord
        fields = [
            'id', 'interaction_type', 'interaction_type_display',
            'target_type', 'content', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']
    
    def get_interaction_type_display(self, obj):
        return obj.get_interaction_type_display()


class LoveResonanceIndexSerializer(serializers.ModelSerializer):
    resonance_level_display = serializers.SerializerMethodField()
    trend_display = serializers.SerializerMethodField()
    
    class Meta:
        model = LoveResonanceIndex
        fields = [
            'id', 'date', 'resonance_score', 'resonance_level',
            'resonance_level_display', 'trend', 'trend_display',
            'interaction_dimension', 'emotion_dimension',
            'sharing_dimension', 'timing_dimension',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_resonance_level_display(self, obj):
        return obj.get_resonance_level_display()
    
    def get_trend_display(self, obj):
        trend_map = {
            'up': '上升 ↗',
            'down': '下降 ↘',
            'stable': '稳定 ➡'
        }
        return trend_map.get(obj.trend, obj.trend)


class WeeklyAnalysisSerializer(serializers.ModelSerializer):
    class Meta:
        model = WeeklyAnalysis
        fields = [
            'id', 'week_start', 'week_end',
            'interaction_frequency_score', 'emotion_sync_score',
            'sharing_willingness_score', 'response_speed_score',
            'total_love_score',
            'user1_diary_count', 'user2_diary_count',
            'user1_emotion_count', 'user2_emotion_count',
            'interaction_count',
            'highlights', 'suggestions',
            'is_claimed', 'claimed_at',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at', 'claimed_at']


class AnalysisReportSerializer(serializers.ModelSerializer):
    report_type_display = serializers.SerializerMethodField()
    
    class Meta:
        model = AnalysisReport
        fields = [
            'id', 'report_type', 'report_type_display',
            'report_period_start', 'report_period_end',
            'title', 'summary', 'data', 'overall_score',
            'is_generated', 'generated_at',
            'created_at'
        ]
        read_only_fields = ['id', 'is_generated', 'generated_at', 'created_at']
    
    def get_report_type_display(self, obj):
        return obj.get_report_type_display()


class ResonanceTrendSerializer(serializers.Serializer):
    date = serializers.DateField()
    score = serializers.FloatField()
    level = serializers.CharField()
    trend = serializers.CharField()


class DimensionBreakdownSerializer(serializers.Serializer):
    name = serializers.CharField()
    display_name = serializers.CharField()
    score = serializers.FloatField()
    weight = serializers.FloatField()


class ComprehensiveAnalysisSerializer(serializers.Serializer):
    current_resonance = LoveResonanceIndexSerializer()
    trend = serializers.ListField(child=ResonanceTrendSerializer())
    dimension_breakdown = serializers.ListField(child=DimensionBreakdownSerializer())
    highlights = serializers.ListField(child=serializers.DictField())
    suggestions = serializers.ListField(child=serializers.DictField())
    stats = serializers.DictField()

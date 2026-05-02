from django.contrib import admin
from .models import InteractionRecord, WeeklyAnalysis, LoveResonanceIndex, AnalysisReport


@admin.register(InteractionRecord)
class InteractionRecordAdmin(admin.ModelAdmin):
    list_display = ['id', 'couple', 'user', 'interaction_type', 'target_type', 'created_at']
    list_filter = ['interaction_type', 'target_type']
    search_fields = ['content']
    readonly_fields = ['id', 'created_at']
    date_hierarchy = 'created_at'


@admin.register(LoveResonanceIndex)
class LoveResonanceIndexAdmin(admin.ModelAdmin):
    list_display = ['id', 'couple', 'date', 'resonance_score', 'resonance_level', 'trend', 'created_at']
    list_filter = ['resonance_level', 'trend']
    readonly_fields = ['id', 'created_at', 'updated_at']
    date_hierarchy = 'date'
    
    fieldsets = (
        (None, {'fields': ('id', 'couple', 'date')}),
        ('指数', {'fields': ('resonance_score', 'resonance_level', 'trend')}),
        ('维度', {'fields': ('interaction_dimension', 'emotion_dimension', 'sharing_dimension', 'timing_dimension')}),
        ('时间', {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(WeeklyAnalysis)
class WeeklyAnalysisAdmin(admin.ModelAdmin):
    list_display = ['id', 'couple', 'week_start', 'week_end', 'total_love_score', 'is_claimed', 'created_at']
    list_filter = ['is_claimed']
    readonly_fields = ['id', 'created_at', 'claimed_at']
    date_hierarchy = 'week_start'
    
    fieldsets = (
        (None, {'fields': ('id', 'couple')}),
        ('周期', {'fields': ('week_start', 'week_end')}),
        ('分数', {
            'fields': (
                'interaction_frequency_score', 'emotion_sync_score',
                'sharing_willingness_score', 'response_speed_score',
                'total_love_score'
            )
        }),
        ('统计', {
            'fields': (
                'user1_diary_count', 'user2_diary_count',
                'user1_emotion_count', 'user2_emotion_count',
                'interaction_count'
            )
        }),
        ('内容', {'fields': ('highlights', 'suggestions', 'dominant_emotion_user1', 'dominant_emotion_user2')}),
        ('领取状态', {'fields': ('is_claimed', 'claimed_at', 'claimed_by')}),
        ('时间', {'fields': ('created_at',)}),
    )


@admin.register(AnalysisReport)
class AnalysisReportAdmin(admin.ModelAdmin):
    list_display = ['id', 'couple', 'report_type', 'title', 'overall_score', 'is_generated', 'created_at']
    list_filter = ['report_type', 'is_generated']
    search_fields = ['title', 'summary']
    readonly_fields = ['id', 'created_at', 'generated_at']
    date_hierarchy = 'created_at'

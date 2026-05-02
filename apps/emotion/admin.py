from django.contrib import admin
from .models import EmotionRecord, EmotionTag, DailyEmotionSummary, EmotionSync


@admin.register(EmotionTag)
class EmotionTagAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'color', 'icon', 'created_at']
    search_fields = ['name']
    readonly_fields = ['id', 'created_at']


@admin.register(EmotionRecord)
class EmotionRecordAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'emotion_type', 'emotion_intensity', 'energy_level', 'is_shared', 'record_time', 'created_at']
    list_filter = ['emotion_type', 'energy_level', 'is_shared']
    search_fields = ['note', 'triggers']
    readonly_fields = ['id', 'created_at']
    date_hierarchy = 'record_time'
    
    fieldsets = (
        (None, {'fields': ('id', 'user', 'couple')}),
        ('情绪信息', {'fields': ('emotion_type', 'emotion_intensity', 'energy_level')}),
        ('描述', {'fields': ('note', 'triggers')}),
        ('选项', {'fields': ('is_shared',)}),
        ('时间', {'fields': ('record_time', 'created_at')}),
    )


@admin.register(DailyEmotionSummary)
class DailyEmotionSummaryAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'date', 'dominant_emotion', 'average_intensity', 'sentiment_score', 'record_count']
    list_filter = ['dominant_emotion']
    search_fields = ['user__username']
    readonly_fields = ['id', 'created_at', 'updated_at']
    date_hierarchy = 'date'


@admin.register(EmotionSync)
class EmotionSyncAdmin(admin.ModelAdmin):
    list_display = ['id', 'couple', 'date', 'user1_emotion', 'user2_emotion', 'sync_score', 'is_emotion_match', 'created_at']
    list_filter = ['is_emotion_match', 'user1_emotion', 'user2_emotion']
    readonly_fields = ['id', 'created_at']
    date_hierarchy = 'date'

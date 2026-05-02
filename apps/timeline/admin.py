from django.contrib import admin
from .models import TimelineEvent, TimelineMedia, TimelineComment, TimelineReaction, Milestone


class TimelineMediaInline(admin.TabularInline):
    model = TimelineMedia
    extra = 0
    readonly_fields = ['id', 'created_at']


class TimelineCommentInline(admin.TabularInline):
    model = TimelineComment
    extra = 0
    readonly_fields = ['id', 'created_at']


class TimelineReactionInline(admin.TabularInline):
    model = TimelineReaction
    extra = 0
    readonly_fields = ['id', 'created_at']


@admin.register(Milestone)
class MilestoneAdmin(admin.ModelAdmin):
    list_display = ['id', 'title', 'date', 'icon', 'color', 'is_anniversary', 'anniversary_years', 'created_at']
    list_filter = ['is_anniversary']
    search_fields = ['title', 'description']
    readonly_fields = ['id', 'created_at', 'updated_at']
    date_hierarchy = 'date'


@admin.register(TimelineEvent)
class TimelineEventAdmin(admin.ModelAdmin):
    list_display = ['id', 'created_by', 'title', 'category', 'importance', 'event_date', 'is_pinned', 'created_at']
    list_filter = ['category', 'importance', 'is_pinned', 'is_encrypted']
    search_fields = ['title', 'description', 'tags', 'location']
    readonly_fields = ['id', 'created_at', 'updated_at']
    date_hierarchy = 'event_date'
    inlines = [TimelineMediaInline, TimelineCommentInline, TimelineReactionInline]
    
    fieldsets = (
        (None, {'fields': ('id', 'created_by', 'couple')}),
        ('基本信息', {'fields': ('title', 'description')}),
        ('分类', {'fields': ('category', 'importance', 'tags')}),
        ('时间地点', {'fields': ('event_date', 'location', 'latitude', 'longitude')}),
        ('选项', {'fields': ('is_pinned', 'is_encrypted')}),
        ('时间', {'fields': ('created_at', 'updated_at')}),
        ('加密', {'fields': ('encrypted_description',)}),
    )


@admin.register(TimelineMedia)
class TimelineMediaAdmin(admin.ModelAdmin):
    list_display = ['id', 'event', 'media_type', 'order', 'created_at']
    list_filter = ['media_type']
    search_fields = ['caption']
    readonly_fields = ['id', 'created_at']
    date_hierarchy = 'created_at'


@admin.register(TimelineComment)
class TimelineCommentAdmin(admin.ModelAdmin):
    list_display = ['id', 'event', 'user', 'content', 'created_at']
    list_filter = ['is_encrypted']
    search_fields = ['content']
    readonly_fields = ['id', 'created_at', 'updated_at']
    date_hierarchy = 'created_at'


@admin.register(TimelineReaction)
class TimelineReactionAdmin(admin.ModelAdmin):
    list_display = ['id', 'event', 'user', 'reaction_type', 'created_at']
    list_filter = ['reaction_type']
    readonly_fields = ['id', 'created_at']
    date_hierarchy = 'created_at'

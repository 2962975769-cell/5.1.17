from django.contrib import admin
from .models import DiaryEntry, MediaContent, Location, Comment, Reaction


class MediaContentInline(admin.TabularInline):
    model = MediaContent
    extra = 0
    readonly_fields = ['id', 'created_at']


class CommentInline(admin.TabularInline):
    model = Comment
    extra = 0
    readonly_fields = ['id', 'created_at']


class ReactionInline(admin.TabularInline):
    model = Reaction
    extra = 0
    readonly_fields = ['id', 'created_at']


class LocationInline(admin.StackedInline):
    model = Location
    can_delete = False
    max_num = 1
    readonly_fields = ['id', 'created_at']


@admin.register(DiaryEntry)
class DiaryEntryAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'title', 'emotion', 'emotion_intensity', 'is_shared', 'entry_date', 'created_at']
    list_filter = ['emotion', 'weather', 'is_shared', 'is_collaborative', 'is_encrypted']
    search_fields = ['title', 'content', 'mood_tags']
    readonly_fields = ['id', 'created_at', 'updated_at']
    date_hierarchy = 'entry_date'
    inlines = [LocationInline, MediaContentInline, CommentInline, ReactionInline]
    
    fieldsets = (
        (None, {'fields': ('id', 'user', 'couple', 'last_edited_by')}),
        ('内容', {'fields': ('title', 'content')}),
        ('情绪', {'fields': ('emotion', 'emotion_intensity', 'weather', 'mood_tags')}),
        ('选项', {'fields': ('is_collaborative', 'is_shared', 'is_encrypted')}),
        ('时间', {'fields': ('entry_date', 'created_at', 'updated_at')}),
        ('加密', {'fields': ('encrypted_content', 'content_iv')}),
    )


@admin.register(MediaContent)
class MediaContentAdmin(admin.ModelAdmin):
    list_display = ['id', 'diary_entry', 'media_type', 'order', 'created_at']
    list_filter = ['media_type']
    search_fields = ['description']
    readonly_fields = ['id', 'created_at']
    date_hierarchy = 'created_at'


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ['id', 'diary_entry', 'place_name', 'city', 'country', 'created_at']
    search_fields = ['address', 'city', 'country', 'place_name']
    readonly_fields = ['id', 'created_at']
    date_hierarchy = 'created_at'


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ['id', 'diary_entry', 'user', 'content', 'created_at']
    list_filter = ['is_encrypted']
    search_fields = ['content']
    readonly_fields = ['id', 'created_at', 'updated_at']
    date_hierarchy = 'created_at'


@admin.register(Reaction)
class ReactionAdmin(admin.ModelAdmin):
    list_display = ['id', 'diary_entry', 'user', 'reaction_type', 'created_at']
    list_filter = ['reaction_type']
    readonly_fields = ['id', 'created_at']
    date_hierarchy = 'created_at'

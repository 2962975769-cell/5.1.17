from django.contrib import admin
from .models import TimeCapsule, CapsuleMedia, CapsuleRecipient


class CapsuleMediaInline(admin.TabularInline):
    model = CapsuleMedia
    extra = 0
    readonly_fields = ['id', 'created_at']


class CapsuleRecipientInline(admin.TabularInline):
    model = CapsuleRecipient
    extra = 0
    readonly_fields = ['id', 'read_at']


@admin.register(TimeCapsule)
class TimeCapsuleAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'title', 'capsule_type', 'unlock_date', 'is_unlocked', 'created_at']
    list_filter = ['capsule_type', 'unlock_trigger', 'is_unlocked', 'is_encrypted']
    search_fields = ['title', 'description', 'content']
    readonly_fields = ['id', 'created_at', 'updated_at', 'unlocked_at']
    date_hierarchy = 'created_at'
    inlines = [CapsuleMediaInline, CapsuleRecipientInline]
    
    fieldsets = (
        (None, {'fields': ('id', 'user', 'couple')}),
        ('基本信息', {'fields': ('title', 'description', 'capsule_type')}),
        ('内容', {'fields': ('content',)}),
        ('解锁设置', {'fields': ('unlock_trigger', 'unlock_date', 'unlock_reminder_sent')}),
        ('状态', {'fields': ('is_unlocked', 'unlocked_at', 'is_encrypted')}),
        ('时间', {'fields': ('created_at', 'updated_at')}),
        ('加密', {'fields': ('encrypted_content',)}),
    )


@admin.register(CapsuleMedia)
class CapsuleMediaAdmin(admin.ModelAdmin):
    list_display = ['id', 'capsule', 'media_type', 'order', 'created_at']
    list_filter = ['media_type']
    search_fields = ['caption']
    readonly_fields = ['id', 'created_at']
    date_hierarchy = 'created_at'


@admin.register(CapsuleRecipient)
class CapsuleRecipientAdmin(admin.ModelAdmin):
    list_display = ['id', 'capsule', 'user', 'has_read', 'read_at', 'created_at']
    list_filter = ['has_read']
    search_fields = ['user__username', 'capsule__title']
    readonly_fields = ['id', 'created_at']
    date_hierarchy = 'created_at'

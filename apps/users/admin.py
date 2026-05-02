from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Couple, CoupleInvitation


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['id', 'username', 'email', 'nickname', 'is_couple', 'is_active', 'is_staff']
    list_filter = ['is_couple', 'is_active', 'is_staff', 'gender']
    search_fields = ['username', 'email', 'nickname']
    readonly_fields = ['id', 'created_at', 'updated_at']
    
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('个人信息', {'fields': ('email', 'nickname', 'avatar', 'phone', 'bio', 'birth_date', 'gender')}),
        ('配对状态', {'fields': ('is_couple', 'couple_invitation_code')}),
        ('权限', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('时间', {'fields': ('last_login', 'date_joined', 'created_at', 'updated_at')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'password1', 'password2'),
        }),
    )


@admin.register(Couple)
class CoupleAdmin(admin.ModelAdmin):
    list_display = ['id', 'user1', 'user2', 'relationship_name', 'together_date', 'is_active', 'created_at']
    list_filter = ['is_active']
    search_fields = ['user1__username', 'user2__username', 'relationship_name']
    readonly_fields = ['id', 'created_at', 'updated_at']
    date_hierarchy = 'created_at'


@admin.register(CoupleInvitation)
class CoupleInvitationAdmin(admin.ModelAdmin):
    list_display = ['id', 'inviter', 'invitee', 'invite_code', 'status', 'expires_at', 'created_at']
    list_filter = ['status']
    search_fields = ['inviter__username', 'invitee__username', 'invite_code']
    readonly_fields = ['id', 'invite_code', 'created_at']
    date_hierarchy = 'created_at'

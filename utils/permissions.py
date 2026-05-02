from rest_framework import permissions
from django.shortcuts import get_object_or_404


class IsCoupleMember(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        return request.user.is_couple
    
    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        
        if hasattr(obj, 'couple'):
            couple = obj.couple
        elif hasattr(obj, 'user'):
            couple = getattr(obj.user, 'couple_as_user1', None) or \
                     getattr(obj.user, 'couple_as_user2', None)
        else:
            return False
        
        if couple:
            return request.user in [couple.user1, couple.user2]
        return False


class IsOwner(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        if hasattr(obj, 'user'):
            return obj.user == request.user
        if hasattr(obj, 'created_by'):
            return obj.created_by == request.user
        return False


class IsCoupleOwnerOrMember(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        
        if hasattr(obj, 'user') and obj.user == request.user:
            return True
        
        if hasattr(obj, 'couple'):
            couple = obj.couple
            if couple:
                return request.user in [couple.user1, couple.user2]
        
        return False


class IsCapsuleOwnerOrRecipient(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        
        if obj.user == request.user:
            return True
        
        if obj.couple and request.user in [obj.couple.user1, obj.couple.user2]:
            return True
        
        if obj.recipients.filter(user=request.user).exists():
            return True
        
        return False


class CapsuleUnlockedPermission(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        
        if obj.user == request.user:
            return True
        
        if obj.is_unlocked:
            if obj.couple and request.user in [obj.couple.user1, obj.couple.user2]:
                return True
            if obj.recipients.filter(user=request.user).exists():
                return True
        
        return False

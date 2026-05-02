from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
import re

from .models import Couple, CoupleInvitation
from utils.encryption import generate_invitation_code, encryption_manager

User = get_user_model()


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)
    password_confirm = serializers.CharField(write_only=True, min_length=6)
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password', 'password_confirm', 'nickname', 'phone']
        read_only_fields = ['id']
    
    def validate(self, data):
        if data['password'] != data['password_confirm']:
            raise serializers.ValidationError('两次密码输入不一致')
        
        if User.objects.filter(email=data.get('email')).exists():
            raise serializers.ValidationError('该邮箱已被注册')
        
        return data
    
    def create(self, validated_data):
        validated_data.pop('password_confirm')
        user = User.objects.create_user(**validated_data)
        return user


class UserLoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)
    
    def validate(self, data):
        user = User.objects.filter(username=data['username']).first()
        if not user:
            raise serializers.ValidationError('用户不存在')
        if not user.check_password(data['password']):
            raise serializers.ValidationError('密码错误')
        return data


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'nickname', 'avatar', 
            'phone', 'bio', 'birth_date', 'gender', 
            'is_couple', 'couple_invitation_code',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'username', 'is_couple', 'couple_invitation_code', 'created_at', 'updated_at']


class UserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['nickname', 'avatar', 'phone', 'bio', 'birth_date', 'gender']


class PartnerSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'nickname', 'avatar', 'bio', 'gender']


class CoupleSerializer(serializers.ModelSerializer):
    user1 = UserSerializer(read_only=True)
    user2 = UserSerializer(read_only=True)
    partner = serializers.SerializerMethodField()
    days_together = serializers.SerializerMethodField()
    
    class Meta:
        model = Couple
        fields = [
            'id', 'user1', 'user2', 'partner', 'relationship_name',
            'together_date', 'anniversary_date', 'days_together',
            'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'user1', 'user2', 'created_at', 'updated_at']
    
    def get_partner(self, obj):
        request = self.context.get('request')
        if request and request.user:
            partner = obj.get_partner(request.user)
            return PartnerSerializer(partner).data
        return None
    
    def get_days_together(self, obj):
        if obj.together_date:
            today = timezone.now().date()
            delta = today - obj.together_date
            return delta.days
        return 0


class CoupleInvitationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CoupleInvitation
        fields = ['invitee']
    
    def validate(self, data):
        user = self.context['request'].user
        
        if user.is_couple:
            raise serializers.ValidationError('您已经是配对状态')
        
        if 'invitee' in data and data['invitee']:
            invitee = data['invitee']
            if invitee == user:
                raise serializers.ValidationError('不能邀请自己')
            if invitee.is_couple:
                raise serializers.ValidationError('对方已经是配对状态')
            if CoupleInvitation.objects.filter(
                inviter=user, invitee=invitee, status='pending'
            ).exists():
                raise serializers.ValidationError('您已经发送过邀请给对方')
        
        return data
    
    def create(self, validated_data):
        inviter = self.context['request'].user
        invite_code = generate_invitation_code()
        
        while CoupleInvitation.objects.filter(invite_code=invite_code).exists():
            invite_code = generate_invitation_code()
        
        invitation = CoupleInvitation.objects.create(
            inviter=inviter,
            invitee=validated_data.get('invitee'),
            invite_code=invite_code,
            expires_at=timezone.now() + timedelta(hours=24)
        )
        
        inviter.couple_invitation_code = invite_code
        inviter.save(update_fields=['couple_invitation_code'])
        
        return invitation


class CoupleInvitationSerializer(serializers.ModelSerializer):
    inviter = UserSerializer(read_only=True)
    invitee = UserSerializer(read_only=True)
    is_expired = serializers.SerializerMethodField()
    
    class Meta:
        model = CoupleInvitation
        fields = [
            'id', 'inviter', 'invitee', 'invite_code', 'status',
            'expires_at', 'accepted_at', 'is_expired', 'created_at'
        ]
        read_only_fields = ['id', 'inviter', 'invitee', 'invite_code', 'expires_at', 'accepted_at', 'created_at']
    
    def get_is_expired(self, obj):
        return obj.is_expired()


class CoupleAcceptInvitationSerializer(serializers.Serializer):
    invite_code = serializers.CharField(max_length=8)
    
    def validate_invite_code(self, value):
        value = value.upper().strip()
        try:
            invitation = CoupleInvitation.objects.get(invite_code=value)
        except CoupleInvitation.DoesNotExist:
            raise serializers.ValidationError('邀请码无效')
        
        if invitation.status != 'pending':
            raise serializers.ValidationError('该邀请已被处理')
        
        if invitation.is_expired():
            raise serializers.ValidationError('该邀请已过期')
        
        return value
    
    def save(self, **kwargs):
        user = self.context['request'].user
        invite_code = self.validated_data['invite_code']
        
        invitation = CoupleInvitation.objects.get(invite_code=invite_code)
        
        if user.is_couple:
            raise serializers.ValidationError('您已经是配对状态')
        
        if invitation.inviter == user:
            raise serializers.ValidationError('不能接受自己的邀请')
        
        if invitation.inviter.is_couple:
            raise serializers.ValidationError('邀请者已经是配对状态')
        
        shared_key = encryption_manager.generate_key()
        shared_key_str = shared_key.decode('utf-8')
        
        couple = Couple.objects.create(
            user1=invitation.inviter,
            user2=user,
            shared_encryption_key=shared_key_str
        )
        
        invitation.inviter.is_couple = True
        invitation.inviter.couple_invitation_code = None
        invitation.inviter.save(update_fields=['is_couple', 'couple_invitation_code'])
        
        user.is_couple = True
        user.couple_invitation_code = None
        user.save(update_fields=['is_couple', 'couple_invitation_code'])
        
        invitation.status = 'accepted'
        invitation.accepted_at = timezone.now()
        invitation.save(update_fields=['status', 'accepted_at'])
        
        CoupleInvitation.objects.filter(
            inviter=user, status='pending'
        ).update(status='declined')
        CoupleInvitation.objects.filter(
            invitee=user, status='pending'
        ).update(status='declined')
        
        return couple

from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import TimeCapsule, CapsuleMedia, CapsuleRecipient
from apps.users.serializers import UserSerializer

User = get_user_model()


class CapsuleMediaSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()
    
    class Meta:
        model = CapsuleMedia
        fields = ['id', 'media_type', 'file', 'file_url', 'caption', 'order']
        read_only_fields = ['id', 'file_url']
    
    def get_file_url(self, obj):
        if obj.file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.file.url)
            return obj.file.url
        return None


class CapsuleRecipientSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = CapsuleRecipient
        fields = ['id', 'user', 'has_read', 'read_at']


class TimeCapsuleSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    media_contents = CapsuleMediaSerializer(many=True, read_only=True)
    recipients = CapsuleRecipientSerializer(many=True, read_only=True)
    days_until_unlock = serializers.SerializerMethodField()
    capsule_type_display = serializers.SerializerMethodField()
    unlock_trigger_display = serializers.SerializerMethodField()
    
    class Meta:
        model = TimeCapsule
        fields = [
            'id', 'user', 'title', 'description', 'capsule_type', 'capsule_type_display',
            'content', 'unlock_trigger', 'unlock_trigger_display',
            'unlock_date', 'days_until_unlock', 'is_unlocked', 'unlocked_at',
            'is_encrypted', 'media_contents', 'recipients',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'user', 'is_unlocked', 'unlocked_at', 'created_at', 'updated_at']
    
    def get_days_until_unlock(self, obj):
        return obj.get_days_until_unlock()
    
    def get_capsule_type_display(self, obj):
        return obj.get_capsule_type_display()
    
    def get_unlock_trigger_display(self, obj):
        return obj.get_unlock_trigger_display()


class TimeCapsuleCreateSerializer(serializers.ModelSerializer):
    recipients = serializers.ListField(
        child=serializers.UUIDField(),
        required=False,
        write_only=True
    )
    media_files = serializers.ListField(
        child=serializers.FileField(),
        required=False,
        write_only=True
    )
    media_types = serializers.ListField(
        child=serializers.ChoiceField(choices=CapsuleMedia.MEDIA_TYPES),
        required=False,
        write_only=True
    )
    media_captions = serializers.ListField(
        child=serializers.CharField(allow_blank=True),
        required=False,
        write_only=True
    )
    
    class Meta:
        model = TimeCapsule
        fields = [
            'title', 'description', 'capsule_type', 'content',
            'unlock_trigger', 'unlock_date', 'is_encrypted',
            'recipients', 'media_files', 'media_types', 'media_captions'
        ]
    
    def validate_unlock_date(self, value):
        if value <= timezone.now():
            raise serializers.ValidationError('解锁日期必须是未来的时间')
        return value
    
    def create(self, validated_data):
        user = self.context['request'].user
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        recipients_data = validated_data.pop('recipients', [])
        media_files = validated_data.pop('media_files', [])
        media_types = validated_data.pop('media_types', [])
        media_captions = validated_data.pop('media_captions', [])
        
        capsule = TimeCapsule.objects.create(
            user=user,
            couple=couple,
            **validated_data
        )
        
        if recipients_data and couple:
            partner = couple.get_partner(user)
            if partner and str(partner.id) in recipients_data:
                CapsuleRecipient.objects.create(
                    capsule=capsule,
                    user=partner
                )
        
        for i, media_file in enumerate(media_files):
            media_type = media_types[i] if i < len(media_types) else 'image'
            caption = media_captions[i] if i < len(media_captions) else ''
            
            CapsuleMedia.objects.create(
                capsule=capsule,
                media_type=media_type,
                file=media_file,
                caption=caption,
                order=i
            )
        
        return capsule

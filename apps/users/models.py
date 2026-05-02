from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
import uuid


class User(AbstractUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nickname = models.CharField('昵称', max_length=50, blank=True, null=True)
    avatar = models.ImageField('头像', upload_to='avatars/', blank=True, null=True)
    phone = models.CharField('手机号', max_length=20, blank=True, null=True)
    bio = models.TextField('个人简介', blank=True, null=True)
    birth_date = models.DateField('生日', blank=True, null=True)
    gender = models.CharField('性别', max_length=10, choices=[
        ('male', '男'),
        ('female', '女'),
        ('other', '其他'),
    ], blank=True, null=True)
    
    is_couple = models.BooleanField('是否已配对', default=False)
    couple_invitation_code = models.CharField('配对邀请码', max_length=8, unique=True, blank=True, null=True)
    
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    
    class Meta:
        db_table = 'users'
        verbose_name = '用户'
        verbose_name_plural = verbose_name
    
    def __str__(self):
        return self.username


class Couple(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user1 = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='couple_as_user1', verbose_name='用户1'
    )
    user2 = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='couple_as_user2', verbose_name='用户2'
    )
    
    relationship_name = models.CharField('关系名称', max_length=100, default='我们的爱情')
    together_date = models.DateField('在一起的日期', blank=True, null=True)
    anniversary_date = models.DateField('纪念日', blank=True, null=True)
    
    shared_encryption_key = models.TextField('共享加密密钥', blank=True, null=True)
    
    is_active = models.BooleanField('是否活跃', default=True)
    
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    
    class Meta:
        db_table = 'couples'
        verbose_name = '情侣配对'
        verbose_name_plural = verbose_name
    
    def __str__(self):
        return f'{self.user1.username} & {self.user2.username}'
    
    def get_partner(self, user):
        if user == self.user1:
            return self.user2
        return self.user1


class CoupleInvitation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    inviter = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='sent_invitations', verbose_name='邀请者'
    )
    invitee = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='received_invitations', 
        verbose_name='被邀请者', blank=True, null=True
    )
    invite_code = models.CharField('邀请码', max_length=8, unique=True)
    
    status = models.CharField('状态', max_length=20, choices=[
        ('pending', '待接受'),
        ('accepted', '已接受'),
        ('declined', '已拒绝'),
        ('expired', '已过期'),
    ], default='pending')
    
    expires_at = models.DateTimeField('过期时间')
    accepted_at = models.DateTimeField('接受时间', blank=True, null=True)
    
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    
    class Meta:
        db_table = 'couple_invitations'
        verbose_name = '情侣邀请'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.inviter.username} -> {self.invitee.username if self.invitee else self.invite_code}'
    
    def is_expired(self):
        return timezone.now() > self.expires_at

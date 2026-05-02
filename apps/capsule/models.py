from django.db import models
from django.conf import settings
from django.utils import timezone
import uuid


class TimeCapsule(models.Model):
    CAPSULE_TYPES = [
        ('single', '单人胶囊'),
        ('couple', '双人胶囊'),
    ]
    
    UNLOCK_TRIGGERS = [
        ('date', '指定日期解锁'),
        ('anniversary', '周年纪念日解锁'),
        ('custom', '自定义条件解锁'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField('标题', max_length=200)
    description = models.TextField('描述', blank=True, null=True)
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, 
        related_name='time_capsules', verbose_name='创建者'
    )
    couple = models.ForeignKey(
        'users.Couple', on_delete=models.CASCADE, 
        related_name='time_capsules', verbose_name='所属情侣', blank=True, null=True
    )
    
    capsule_type = models.CharField('胶囊类型', max_length=20, choices=CAPSULE_TYPES, default='single')
    
    content = models.TextField('内容')
    encrypted_content = models.TextField('加密内容', blank=True, null=True)
    content_iv = models.CharField('加密向量', max_length=32, blank=True, null=True)
    
    unlock_trigger = models.CharField('解锁触发方式', max_length=20, choices=UNLOCK_TRIGGERS, default='date')
    unlock_date = models.DateTimeField('解锁日期')
    unlock_reminder_sent = models.BooleanField('解锁提醒已发送', default=False)
    
    is_unlocked = models.BooleanField('是否已解锁', default=False)
    unlocked_at = models.DateTimeField('解锁时间', blank=True, null=True)
    
    is_encrypted = models.BooleanField('是否加密', default=True)
    
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    
    class Meta:
        db_table = 'time_capsules'
        verbose_name = '时空胶囊'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.title} - {self.user.username}'
    
    def check_unlock(self):
        if self.is_unlocked:
            return False
        if timezone.now() >= self.unlock_date:
            self.is_unlocked = True
            self.unlocked_at = timezone.now()
            self.save(update_fields=['is_unlocked', 'unlocked_at'])
            return True
        return False
    
    def get_days_until_unlock(self):
        if self.is_unlocked:
            return 0
        now = timezone.now()
        if now >= self.unlock_date:
            return 0
        return (self.unlock_date - now).days


class CapsuleMedia(models.Model):
    MEDIA_TYPES = [
        ('image', '图片'),
        ('audio', '语音'),
        ('video', '视频'),
        ('document', '文档'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    capsule = models.ForeignKey(
        TimeCapsule, on_delete=models.CASCADE, 
        related_name='media_contents', verbose_name='所属胶囊'
    )
    
    media_type = models.CharField('媒体类型', max_length=20, choices=MEDIA_TYPES)
    file = models.FileField('文件', upload_to='capsule_media/%Y/%m/%d/')
    
    caption = models.CharField('标题/说明', max_length=500, blank=True, null=True)
    order = models.IntegerField('排序', default=0)
    
    is_encrypted = models.BooleanField('是否加密', default=True)
    encrypted_key = models.TextField('加密密钥', blank=True, null=True)
    
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    
    class Meta:
        db_table = 'capsule_media'
        verbose_name = '胶囊媒体'
        verbose_name_plural = verbose_name
        ordering = ['order', 'created_at']
    
    def __str__(self):
        return f'{self.get_media_type_display()} - {self.capsule.title}'


class CapsuleRecipient(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    capsule = models.ForeignKey(
        TimeCapsule, on_delete=models.CASCADE, 
        related_name='recipients', verbose_name='所属胶囊'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, 
        related_name='received_capsules', verbose_name='接收者'
    )
    
    has_read = models.BooleanField('是否已读', default=False)
    read_at = models.DateTimeField('阅读时间', blank=True, null=True)
    
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    
    class Meta:
        db_table = 'capsule_recipients'
        verbose_name = '胶囊接收者'
        verbose_name_plural = verbose_name
        unique_together = ['capsule', 'user']
    
    def __str__(self):
        return f'{self.user.username} - {self.capsule.title}'

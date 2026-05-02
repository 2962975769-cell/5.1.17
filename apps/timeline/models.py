from django.db import models
from django.conf import settings
from django.utils import timezone
import uuid


class TimelineEvent(models.Model):
    EVENT_CATEGORIES = [
        ('milestone', '里程碑'),
        ('daily', '日常点滴'),
        ('travel', '旅行'),
        ('celebration', '庆祝'),
        ('gift', '礼物'),
        ('letter', '信件'),
        ('other', '其他'),
    ]
    
    IMPORTANCE_LEVELS = [
        (1, '普通'),
        (2, '重要'),
        (3, '非常重要'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    couple = models.ForeignKey(
        'users.Couple', on_delete=models.CASCADE, 
        related_name='timeline_events', verbose_name='所属情侣'
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, 
        related_name='created_events', verbose_name='创建者'
    )
    
    title = models.CharField('事件标题', max_length=200)
    description = models.TextField('事件描述', blank=True, null=True)
    
    category = models.CharField('事件分类', max_length=20, choices=EVENT_CATEGORIES, default='daily')
    importance = models.IntegerField('重要程度', choices=IMPORTANCE_LEVELS, default=1)
    
    event_date = models.DateTimeField('事件时间', default=timezone.now)
    location = models.CharField('地点', max_length=200, blank=True, null=True)
    latitude = models.DecimalField('纬度', max_digits=10, decimal_places=7, blank=True, null=True)
    longitude = models.DecimalField('经度', max_digits=10, decimal_places=7, blank=True, null=True)
    
    tags = models.JSONField('标签', default=list, blank=True)
    
    is_encrypted = models.BooleanField('是否加密', default=False)
    encrypted_description = models.TextField('加密描述', blank=True, null=True)
    
    is_pinned = models.BooleanField('是否置顶', default=False)
    
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    
    class Meta:
        db_table = 'timeline_events'
        verbose_name = '时间轴事件'
        verbose_name_plural = verbose_name
        ordering = ['-event_date', '-created_at']
    
    def __str__(self):
        return f'{self.title} - {self.event_date}'
    
    def get_media_count(self):
        return self.media_contents.count()


class TimelineMedia(models.Model):
    MEDIA_TYPES = [
        ('image', '图片'),
        ('audio', '语音'),
        ('video', '视频'),
        ('document', '文档'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey(
        TimelineEvent, on_delete=models.CASCADE, 
        related_name='media_contents', verbose_name='所属事件'
    )
    
    media_type = models.CharField('媒体类型', max_length=20, choices=MEDIA_TYPES)
    file = models.FileField('文件', upload_to='timeline_media/%Y/%m/%d/')
    thumbnail = models.ImageField('缩略图', upload_to='timeline_thumbnails/', blank=True, null=True)
    
    caption = models.CharField('标题/说明', max_length=500, blank=True, null=True)
    order = models.IntegerField('排序', default=0)
    
    is_encrypted = models.BooleanField('是否加密', default=False)
    encrypted_key = models.TextField('加密密钥', blank=True, null=True)
    
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    
    class Meta:
        db_table = 'timeline_media'
        verbose_name = '时间轴媒体'
        verbose_name_plural = verbose_name
        ordering = ['order', 'created_at']
    
    def __str__(self):
        return f'{self.get_media_type_display()} - {self.event.title}'


class TimelineComment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey(
        TimelineEvent, on_delete=models.CASCADE, 
        related_name='comments', verbose_name='所属事件'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, 
        related_name='timeline_comments', verbose_name='评论者'
    )
    
    content = models.TextField('评论内容')
    encrypted_content = models.TextField('加密内容', blank=True, null=True)
    is_encrypted = models.BooleanField('是否加密', default=False)
    
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    
    class Meta:
        db_table = 'timeline_comments'
        verbose_name = '时间轴评论'
        verbose_name_plural = verbose_name
        ordering = ['created_at']
    
    def __str__(self):
        return f'{self.user.username} - {self.content[:30]}'


class TimelineReaction(models.Model):
    REACTION_CHOICES = [
        ('heart', '❤️ 爱心'),
        ('star', '⭐ 星星'),
        ('love', '🥰 喜爱'),
        ('happy', '😊 开心'),
        ('tear', '😢 感动'),
        ('fire', '🔥 燃'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey(
        TimelineEvent, on_delete=models.CASCADE, 
        related_name='reactions', verbose_name='所属事件'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, 
        related_name='timeline_reactions', verbose_name='反应者'
    )
    
    reaction_type = models.CharField('反应类型', max_length=20, choices=REACTION_CHOICES)
    
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    
    class Meta:
        db_table = 'timeline_reactions'
        verbose_name = '时间轴反应'
        verbose_name_plural = verbose_name
        unique_together = ['event', 'user', 'reaction_type']
        ordering = ['created_at']
    
    def __str__(self):
        return f'{self.user.username} - {self.get_reaction_type_display()}'


class Milestone(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    couple = models.ForeignKey(
        'users.Couple', on_delete=models.CASCADE, 
        related_name='milestones', verbose_name='所属情侣'
    )
    
    title = models.CharField('里程碑标题', max_length=200)
    description = models.TextField('描述', blank=True, null=True)
    
    date = models.DateField('日期')
    
    icon = models.CharField('图标', max_length=50, default='💝')
    color = models.CharField('颜色', max_length=7, default='#FF6B6B')
    
    is_anniversary = models.BooleanField('是否为纪念日', default=False)
    anniversary_years = models.IntegerField('周年数', blank=True, null=True)
    
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    
    class Meta:
        db_table = 'milestones'
        verbose_name = '里程碑'
        verbose_name_plural = verbose_name
        ordering = ['-date']
    
    def __str__(self):
        return f'{self.title} - {self.date}'

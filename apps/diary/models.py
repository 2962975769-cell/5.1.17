from django.db import models
from django.conf import settings
from django.utils import timezone
import uuid


class DiaryEntry(models.Model):
    EMOTION_CHOICES = [
        ('happy', '开心'),
        ('excited', '兴奋'),
        ('peaceful', '平静'),
        ('tired', '疲惫'),
        ('sad', '难过'),
        ('angry', '生气'),
        ('anxious', '焦虑'),
        ('grateful', '感恩'),
        ('loving', '甜蜜'),
        ('nostalgic', '怀旧'),
    ]
    
    WEATHER_CHOICES = [
        ('sunny', '晴天'),
        ('cloudy', '多云'),
        ('rainy', '雨天'),
        ('snowy', '雪天'),
        ('windy', '大风'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, 
        related_name='diary_entries', verbose_name='作者'
    )
    couple = models.ForeignKey(
        'users.Couple', on_delete=models.CASCADE, 
        related_name='diary_entries', verbose_name='所属情侣'
    )
    
    title = models.CharField('标题', max_length=200, blank=True, null=True)
    content = models.TextField('内容')
    
    encrypted_content = models.TextField('加密内容', blank=True, null=True)
    content_iv = models.CharField('加密向量', max_length=32, blank=True, null=True)
    
    emotion = models.CharField('情绪', max_length=20, choices=EMOTION_CHOICES, default='peaceful')
    emotion_intensity = models.IntegerField('情绪强度', default=5, help_text='1-10分')
    
    weather = models.CharField('天气', max_length=20, choices=WEATHER_CHOICES, blank=True, null=True)
    mood_tags = models.JSONField('心情标签', default=list, blank=True)
    
    is_collaborative = models.BooleanField('是否协同编辑', default=False)
    collaborators = models.ManyToManyField(
        settings.AUTH_USER_MODEL, related_name='collaborated_entries', 
        verbose_name='协作者', blank=True
    )
    
    is_shared = models.BooleanField('是否共享', default=True)
    is_encrypted = models.BooleanField('是否加密', default=False)
    
    entry_date = models.DateTimeField('日记时间', default=timezone.now)
    
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    last_edited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, 
        related_name='last_edited_entries', verbose_name='最后编辑者', blank=True, null=True
    )
    
    class Meta:
        db_table = 'diary_entries'
        verbose_name = '日记条目'
        verbose_name_plural = verbose_name
        ordering = ['-entry_date', '-created_at']
    
    def __str__(self):
        return f'{self.user.username} - {self.title or self.content[:30]}'


class MediaContent(models.Model):
    MEDIA_TYPES = [
        ('image', '图片'),
        ('audio', '语音'),
        ('video', '视频'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    diary_entry = models.ForeignKey(
        DiaryEntry, on_delete=models.CASCADE, 
        related_name='media_contents', verbose_name='所属日记'
    )
    
    media_type = models.CharField('媒体类型', max_length=20, choices=MEDIA_TYPES)
    file = models.FileField('文件', upload_to='diary_media/%Y/%m/%d/')
    thumbnail = models.ImageField('缩略图', upload_to='diary_thumbnails/', blank=True, null=True)
    
    description = models.CharField('描述', max_length=500, blank=True, null=True)
    order = models.IntegerField('排序', default=0)
    
    is_encrypted = models.BooleanField('是否加密', default=False)
    encrypted_key = models.TextField('加密密钥', blank=True, null=True)
    
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    
    class Meta:
        db_table = 'media_contents'
        verbose_name = '媒体内容'
        verbose_name_plural = verbose_name
        ordering = ['order', 'created_at']
    
    def __str__(self):
        return f'{self.get_media_type_display()} - {self.diary_entry}'


class Location(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    diary_entry = models.OneToOneField(
        DiaryEntry, on_delete=models.CASCADE, 
        related_name='location', verbose_name='所属日记'
    )
    
    latitude = models.DecimalField('纬度', max_digits=10, decimal_places=7)
    longitude = models.DecimalField('经度', max_digits=10, decimal_places=7)
    
    address = models.CharField('地址', max_length=500, blank=True, null=True)
    city = models.CharField('城市', max_length=100, blank=True, null=True)
    country = models.CharField('国家', max_length=100, blank=True, null=True)
    
    place_name = models.CharField('地点名称', max_length=200, blank=True, null=True)
    
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    
    class Meta:
        db_table = 'locations'
        verbose_name = '地理位置'
        verbose_name_plural = verbose_name
    
    def __str__(self):
        return f'{self.place_name or self.address} ({self.latitude}, {self.longitude})'


class Comment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    diary_entry = models.ForeignKey(
        DiaryEntry, on_delete=models.CASCADE, 
        related_name='comments', verbose_name='所属日记'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, 
        related_name='comments', verbose_name='评论者'
    )
    
    content = models.TextField('评论内容')
    encrypted_content = models.TextField('加密内容', blank=True, null=True)
    
    is_encrypted = models.BooleanField('是否加密', default=False)
    
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    
    class Meta:
        db_table = 'comments'
        verbose_name = '评论'
        verbose_name_plural = verbose_name
        ordering = ['created_at']
    
    def __str__(self):
        return f'{self.user.username} 评论: {self.content[:30]}'


class Reaction(models.Model):
    REACTION_CHOICES = [
        ('heart', '❤️ 爱心'),
        ('laugh', '😂 大笑'),
        ('cry', '😢 流泪'),
        ('surprise', '😲 惊讶'),
        ('love', '🥰 喜爱'),
        ('thoughtful', '🤔 思考'),
        ('hug', '🤗 拥抱'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    diary_entry = models.ForeignKey(
        DiaryEntry, on_delete=models.CASCADE, 
        related_name='reactions', verbose_name='所属日记'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, 
        related_name='reactions', verbose_name='反应者'
    )
    
    reaction_type = models.CharField('反应类型', max_length=20, choices=REACTION_CHOICES)
    
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    
    class Meta:
        db_table = 'reactions'
        verbose_name = '情绪反应'
        verbose_name_plural = verbose_name
        unique_together = ['diary_entry', 'user', 'reaction_type']
        ordering = ['created_at']
    
    def __str__(self):
        return f'{self.user.username} - {self.get_reaction_type_display()}'

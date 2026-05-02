from django.db import models
from django.conf import settings
from django.utils import timezone
import uuid


class EmotionRecord(models.Model):
    EMOTION_TYPES = [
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
        ('bored', '无聊'),
        ('stressed', '压力大'),
    ]
    
    ENERGY_LEVELS = [
        (1, '极低'),
        (2, '低'),
        (3, '中等'),
        (4, '高'),
        (5, '极高'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, 
        related_name='emotion_records', verbose_name='用户'
    )
    couple = models.ForeignKey(
        'users.Couple', on_delete=models.CASCADE, 
        related_name='emotion_records', verbose_name='所属情侣'
    )
    
    emotion_type = models.CharField('情绪类型', max_length=20, choices=EMOTION_TYPES)
    emotion_intensity = models.IntegerField('情绪强度', default=5, help_text='1-10分')
    energy_level = models.IntegerField('能量水平', choices=ENERGY_LEVELS, default=3)
    
    note = models.TextField('心情描述', blank=True, null=True)
    triggers = models.JSONField('情绪触发因素', default=list, blank=True)
    
    is_shared = models.BooleanField('是否共享给伴侣', default=True)
    
    record_time = models.DateTimeField('记录时间', default=timezone.now)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    
    class Meta:
        db_table = 'emotion_records'
        verbose_name = '情绪记录'
        verbose_name_plural = verbose_name
        ordering = ['-record_time', '-created_at']
    
    def __str__(self):
        return f'{self.user.username} - {self.get_emotion_type_display()} ({self.emotion_intensity})'
    
    def get_sentiment_score(self):
        positive_emotions = ['happy', 'excited', 'grateful', 'loving', 'peaceful']
        negative_emotions = ['sad', 'angry', 'anxious', 'stressed', 'tired', 'bored']
        
        if self.emotion_type in positive_emotions:
            return self.emotion_intensity * 10
        elif self.emotion_type in negative_emotions:
            return -self.emotion_intensity * 10
        else:
            return 0


class EmotionTag(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField('标签名称', max_length=50, unique=True)
    color = models.CharField('标签颜色', max_length=7, default='#FF6B6B')
    icon = models.CharField('图标', max_length=50, blank=True, null=True)
    
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    
    class Meta:
        db_table = 'emotion_tags'
        verbose_name = '情绪标签'
        verbose_name_plural = verbose_name
    
    def __str__(self):
        return self.name


class DailyEmotionSummary(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, 
        related_name='daily_summaries', verbose_name='用户'
    )
    couple = models.ForeignKey(
        'users.Couple', on_delete=models.CASCADE, 
        related_name='daily_summaries', verbose_name='所属情侣'
    )
    
    date = models.DateField('日期')
    
    dominant_emotion = models.CharField('主导情绪', max_length=20, choices=EmotionRecord.EMOTION_TYPES)
    average_intensity = models.FloatField('平均情绪强度', default=0)
    sentiment_score = models.FloatField('情感分数', default=0)
    
    record_count = models.IntegerField('记录条数', default=0)
    most_common_triggers = models.JSONField('最常见触发因素', default=list, blank=True)
    
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    
    class Meta:
        db_table = 'daily_emotion_summaries'
        verbose_name = '每日情绪摘要'
        verbose_name_plural = verbose_name
        unique_together = ['user', 'date']
        ordering = ['-date']
    
    def __str__(self):
        return f'{self.user.username} - {self.date}'


class EmotionSync(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    couple = models.ForeignKey(
        'users.Couple', on_delete=models.CASCADE, 
        related_name='emotion_syncs', verbose_name='所属情侣'
    )
    
    date = models.DateField('日期')
    
    user1_emotion = models.CharField('用户1情绪', max_length=20, choices=EmotionRecord.EMOTION_TYPES)
    user2_emotion = models.CharField('用户2情绪', max_length=20, choices=EmotionRecord.EMOTION_TYPES)
    
    user1_intensity = models.IntegerField('用户1强度', default=5)
    user2_intensity = models.IntegerField('用户2强度', default=5)
    
    sync_score = models.FloatField('情绪同步分数', default=0)
    is_emotion_match = models.BooleanField('情绪是否匹配', default=False)
    
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    
    class Meta:
        db_table = 'emotion_syncs'
        verbose_name = '情绪同步'
        verbose_name_plural = verbose_name
        unique_together = ['couple', 'date']
        ordering = ['-date']
    
    def __str__(self):
        return f'{self.couple} - {self.date} (同步分: {self.sync_score})'

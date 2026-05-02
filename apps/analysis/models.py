from django.db import models
from django.conf import settings
from django.utils import timezone
import uuid


class InteractionRecord(models.Model):
    INTERACTION_TYPES = [
        ('view_diary', '查看日记'),
        ('comment_diary', '评论日记'),
        ('reaction_diary', '情绪反应'),
        ('view_timeline', '查看时间轴'),
        ('comment_timeline', '评论时间轴'),
        ('create_capsule', '创建胶囊'),
        ('view_capsule', '查看胶囊'),
        ('create_emotion', '记录情绪'),
        ('view_emotion', '查看情绪'),
        ('send_message', '发送消息'),
        ('other', '其他'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    couple = models.ForeignKey(
        'users.Couple', on_delete=models.CASCADE, 
        related_name='interaction_records', verbose_name='所属情侣'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, 
        related_name='interactions', verbose_name='用户'
    )
    partner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, 
        related_name='partner_interactions', verbose_name='伴侣', blank=True, null=True
    )
    
    interaction_type = models.CharField('互动类型', max_length=30, choices=INTERACTION_TYPES)
    target_type = models.CharField('目标类型', max_length=50, blank=True, null=True)
    target_id = models.UUIDField('目标ID', blank=True, null=True)
    
    content = models.TextField('互动内容', blank=True, null=True)
    
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    
    class Meta:
        db_table = 'interaction_records'
        verbose_name = '互动记录'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.user.username} - {self.get_interaction_type_display()}'


class WeeklyAnalysis(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    couple = models.ForeignKey(
        'users.Couple', on_delete=models.CASCADE, 
        related_name='weekly_analyses', verbose_name='所属情侣'
    )
    
    week_start = models.DateField('周开始日期')
    week_end = models.DateField('周结束日期')
    
    interaction_frequency_score = models.FloatField('互动频率分数', default=0)
    emotion_sync_score = models.FloatField('情绪同步分数', default=0)
    sharing_willingness_score = models.FloatField('分享意愿分数', default=0)
    response_speed_score = models.FloatField('响应速度分数', default=0)
    
    total_love_score = models.FloatField('综合爱情分数', default=0)
    
    user1_diary_count = models.IntegerField('用户1日记数', default=0)
    user2_diary_count = models.IntegerField('用户2日记数', default=0)
    
    user1_emotion_count = models.IntegerField('用户1情绪记录数', default=0)
    user2_emotion_count = models.IntegerField('用户2情绪记录数', default=0)
    
    interaction_count = models.IntegerField('总互动次数', default=0)
    
    dominant_emotion_user1 = models.CharField('用户1主导情绪', max_length=20, blank=True, null=True)
    dominant_emotion_user2 = models.CharField('用户2主导情绪', max_length=20, blank=True, null=True)
    
    highlights = models.JSONField('本周亮点', default=list, blank=True)
    suggestions = models.JSONField('建议', default=list, blank=True)
    
    is_claimed = models.BooleanField('是否已领取', default=False)
    claimed_at = models.DateTimeField('领取时间', blank=True, null=True)
    claimed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, 
        related_name='claimed_analyses', verbose_name='领取者', blank=True, null=True
    )
    
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    
    class Meta:
        db_table = 'weekly_analyses'
        verbose_name = '周分析报告'
        verbose_name_plural = verbose_name
        unique_together = ['couple', 'week_start']
        ordering = ['-week_start']
    
    def __str__(self):
        return f'{self.couple} - {self.week_start} 至 {self.week_end}'


class LoveResonanceIndex(models.Model):
    RESONANCE_LEVELS = [
        ('low', '较低'),
        ('medium', '一般'),
        ('high', '较高'),
        ('excellent', '极佳'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    couple = models.ForeignKey(
        'users.Couple', on_delete=models.CASCADE, 
        related_name='love_resonance_indices', verbose_name='所属情侣'
    )
    
    date = models.DateField('日期')
    
    resonance_score = models.FloatField('情感共鸣指数', default=0)
    resonance_level = models.CharField('共鸣等级', max_length=20, choices=RESONANCE_LEVELS, default='medium')
    
    interaction_dimension = models.FloatField('互动维度', default=0)
    emotion_dimension = models.FloatField('情感维度', default=0)
    sharing_dimension = models.FloatField('分享维度', default=0)
    timing_dimension = models.FloatField('时机维度', default=0)
    
    trend = models.CharField('趋势', max_length=20, choices=[
        ('up', '上升'),
        ('down', '下降'),
        ('stable', '稳定'),
    ], default='stable')
    
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    
    class Meta:
        db_table = 'love_resonance_indices'
        verbose_name = '情感共鸣指数'
        verbose_name_plural = verbose_name
        unique_together = ['couple', 'date']
        ordering = ['-date']
    
    def __str__(self):
        return f'{self.couple} - {self.date} (共鸣分: {self.resonance_score})'
    
    def calculate_resonance_level(self):
        if self.resonance_score >= 80:
            return 'excellent'
        elif self.resonance_score >= 60:
            return 'high'
        elif self.resonance_score >= 40:
            return 'medium'
        else:
            return 'low'


class AnalysisReport(models.Model):
    REPORT_TYPES = [
        ('weekly', '周报'),
        ('monthly', '月报'),
        ('anniversary', '周年报'),
        ('custom', '自定义'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    couple = models.ForeignKey(
        'users.Couple', on_delete=models.CASCADE, 
        related_name='analysis_reports', verbose_name='所属情侣'
    )
    
    report_type = models.CharField('报告类型', max_length=20, choices=REPORT_TYPES, default='weekly')
    report_period_start = models.DateField('报告开始日期')
    report_period_end = models.DateField('报告结束日期')
    
    title = models.CharField('报告标题', max_length=200)
    summary = models.TextField('报告摘要', blank=True, null=True)
    
    data = models.JSONField('报告数据', default=dict)
    
    overall_score = models.FloatField('总体评分', default=0)
    
    is_generated = models.BooleanField('是否已生成', default=False)
    generated_at = models.DateTimeField('生成时间', blank=True, null=True)
    
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    
    class Meta:
        db_table = 'analysis_reports'
        verbose_name = '分析报告'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.title} - {self.report_type}'

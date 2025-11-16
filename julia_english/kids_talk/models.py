from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
from datetime import timedelta

class User(AbstractUser):
    first_name = models.CharField(max_length=30)
    last_name = models.CharField(max_length=30)
    age = models.IntegerField()
    created_at = models.DateTimeField(default=timezone.now)
    
    @property
    def age_group(self):
        if 3 <= self.age <= 5:
            return 'beginner'
        elif 6 <= self.age <= 8:
            return 'intermediate'
        elif 9 <= self.age <= 12:
            return 'advanced'
        return 'beginner'
    
    @property
    def age_group_chinese(self):
        groups = {
            'beginner': '啟蒙組 (3-5歲)',
            'intermediate': '成長組 (6-8歲)',
            'advanced': '進階組 (9-12歲)'
        }
        return groups.get(self.age_group, '啟蒙組 (3-5歲)')

class Topic(models.Model):
    unit_number = models.CharField(max_length=10)
    title_chinese = models.CharField(max_length=200)
    title_english = models.CharField(max_length=200)
    age_group = models.CharField(max_length=20, choices=[
        ('beginner', '啟蒙組 (3-5歲)'),
        ('intermediate', '成長組 (6-8歲)'),
        ('advanced', '進階組 (9-12歲)')
    ])
    subtopics = models.TextField()  # JSON field for subtopics
    created_at = models.DateTimeField(default=timezone.now)
    
    def __str__(self):
        return f"{self.unit_number}: {self.title_chinese}"

    def completed_conversations_count(self, user):
        return self.conversation_set.filter(is_completed=True, user=user).count()

class Conversation(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE)
    mode = models.CharField(max_length=50, default='conversation', choices=[
        ('conversation', '情境對話練習'),
        ('sentence', '單句生成練習'),
        ('audio', '對話練習')
    ])
    started_at = models.DateTimeField(default=timezone.now)
    completed_at = models.DateTimeField(null=True, blank=True)
    is_completed = models.BooleanField(default=False)
    summary = models.TextField(blank=True)

    @property
    def duration(self):
        if not self.started_at or not self.completed_at:
            return "--"
        
        delta = self.completed_at - self.started_at
        total_seconds = int(delta.total_seconds())
        
        days = total_seconds // 86400
        remaining_seconds = total_seconds % 86400
        hours = remaining_seconds // 3600
        remaining_seconds %= 3600
        minutes = remaining_seconds // 60
        
        parts = []
        if days > 0:
            parts.append(f"{days}天")
        if hours > 0:
            parts.append(f"{hours}小時")
        if minutes > 0 or not parts:  # Show minutes if no other parts or if minutes exist
            parts.append(f"{minutes}分鐘")
        
        return " ".join(parts)
    
class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    is_from_user = models.BooleanField()
    content = models.TextField()
    timestamp = models.DateTimeField(default=timezone.now)
    is_voice = models.BooleanField(default=False)
    audio_file = models.CharField(max_length=255, blank=True, null=True)

# class UserProgress(models.Model):
#     user = models.OneToOneField(User, on_delete=models.CASCADE)
#     total_conversations = models.IntegerField(default=0)
#     total_messages = models.IntegerField(default=0)
#     topics_completed = models.IntegerField(default=0)
#     days_active = models.IntegerField(default=0)
#     last_activity = models.DateTimeField(default=timezone.now)
    
#     def update_progress(self):
#         self.total_conversations = Conversation.objects.filter(user=self.user).count()
#         self.total_messages = Message.objects.filter(
#             conversation__user=self.user, is_from_user=True
#         ).count()
#         self.topics_completed = Conversation.objects.filter(
#             user=self.user, is_completed=True
#         ).count()
#         self.last_activity = timezone.now()
#         self.save()

class UserProgress(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    total_conversations = models.IntegerField(default=0)
    total_messages = models.IntegerField(default=0)
    topics_completed = models.IntegerField(default=0)
    days_active = models.IntegerField(default=0)
    last_activity = models.DateTimeField(default=timezone.now)
   
    def update_progress(self):
        self.total_conversations = Conversation.objects.filter(user=self.user).count()
        self.total_messages = Message.objects.filter(
            conversation__user=self.user, is_from_user=True
        ).count()
        self.topics_completed = Conversation.objects.filter(
            user=self.user, is_completed=True
        ).count()
        
        # Calculate days_active by counting unique dates from user messages
        unique_days = Message.objects.filter(
            conversation__user=self.user, 
            is_from_user=True
        ).extra(
            select={'date': 'DATE(timestamp)'}
        ).values('date').distinct().count()
        
        self.days_active = unique_days
        self.last_activity = timezone.now()
        self.save()

    # Alternative method using date truncation (more database-agnostic)
    # def update_progress_alternative(self):
    #     from django.db.models import functions
        
    #     self.total_conversations = Conversation.objects.filter(user=self.user).count()
    #     self.total_messages = Message.objects.filter(
    #         conversation__user=self.user, is_from_user=True
    #     ).count()
    #     self.topics_completed = Conversation.objects.filter(
    #         user=self.user, is_completed=True
    #     ).count()
        
    #     # Calculate days_active using TruncDate (works across different databases)
    #     unique_days = Message.objects.filter(
    #         conversation__user=self.user, 
    #         is_from_user=True
    #     ).annotate(
    #         date=functions.TruncDate('timestamp')
    #     ).values('date').distinct().count()
        
    #     self.days_active = unique_days
    #     self.last_activity = timezone.now()
    #     self.save()

class PendingEmailChange(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    new_email = models.EmailField(unique=True)
    token = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    def save(self, *args, **kwargs):
        if not self.pk: # Only set expires_at on creation
            self.expires_at = timezone.now() + timedelta(hours=24)
        super().save(*args, **kwargs)

    def is_expired(self):
        return timezone.now() > self.expires_at

    def __str__(self):
        return f"Pending email change for {self.user.username} to {self.new_email}"

class TemporaryUser(models.Model):
    username = models.CharField(max_length=150, unique=True)
    first_name = models.CharField(max_length=30)
    last_name = models.CharField(max_length=30)
    email = models.EmailField(unique=True)
    age = models.IntegerField()
    password = models.CharField(max_length=128) # Store hashed password
    token = models.CharField(max_length=100, unique=True, null=True, blank=True) # Add token field
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    def save(self, *args, **kwargs):
        if not self.pk:
            self.expires_at = timezone.now() + timedelta(hours=24)
        super().save(*args, **kwargs)

    def is_expired(self):
        return timezone.now() > self.expires_at

    def __str__(self):
        return self.username

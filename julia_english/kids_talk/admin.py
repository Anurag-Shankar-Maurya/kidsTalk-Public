from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Topic, Conversation, Message, UserProgress

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'first_name', 'last_name', 'email', 'age', 'age_group', 'date_joined')
    list_filter = ('age', 'date_joined')
    search_fields = ('username', 'first_name', 'last_name', 'email')
    
    fieldsets = UserAdmin.fieldsets + (
        ('Additional Info', {'fields': ('age',)}),
    )

@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ('unit_number', 'title_chinese', 'title_english', 'age_group', 'created_at')
    list_filter = ('age_group', 'created_at')
    search_fields = ('title_chinese', 'title_english', 'unit_number')

@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ('user', 'topic', 'started_at', 'completed_at', 'is_completed')
    list_filter = ('is_completed', 'started_at', 'completed_at')
    search_fields = ('user__username', 'topic__title_chinese')

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('conversation', 'is_from_user', 'content_preview', 'timestamp', 'is_voice')
    list_filter = ('is_from_user', 'is_voice', 'timestamp')
    search_fields = ('content',)
    
    def content_preview(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    content_preview.short_description = 'Content Preview'

@admin.register(UserProgress)
class UserProgressAdmin(admin.ModelAdmin):
    list_display = ('user', 'total_conversations', 'total_messages', 'topics_completed', 'days_active', 'last_activity')
    list_filter = ('last_activity',)
    search_fields = ('user__username',)

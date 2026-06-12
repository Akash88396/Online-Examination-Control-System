from django.contrib import admin
from .models import UserProfile

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'department', 'roll_number', 'face_registered', 'is_active_user']
    list_filter = ['role', 'face_registered', 'is_active_user']
    search_fields = ['user__email', 'user__first_name', 'roll_number']

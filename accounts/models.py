from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


class UserProfile(models.Model):
    ROLE = [('admin', 'Admin'), ('faculty', 'Faculty'), ('student', 'Student')]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=10, choices=ROLE, default='student')
    phone = models.CharField(max_length=20, blank=True)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    department = models.CharField(max_length=100, blank=True)
    is_active_user = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    # Student-specific
    roll_number = models.CharField(max_length=30, blank=True, unique=True, null=True)
    year_of_study = models.PositiveIntegerField(null=True, blank=True)
    face_registered = models.BooleanField(default=False)
    face_snapshot   = models.TextField(blank=True, default='')  # base64 JPEG

    # Faculty-specific
    designation = models.CharField(max_length=100, blank=True)
    employee_id = models.CharField(max_length=30, blank=True)

    def initials(self):
        fn = self.user.first_name[:1].upper() if self.user.first_name else ''
        ln = self.user.last_name[:1].upper() if self.user.last_name else ''
        return fn + ln or self.user.email[:2].upper()

    def full_name(self):
        return self.user.get_full_name() or self.user.email

    def __str__(self):
        return f"{self.full_name()} ({self.role})"

    class Meta:
        ordering = ['user__first_name']


@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_profile(sender, instance, **kwargs):
    if hasattr(instance, 'profile'):
        instance.profile.save()

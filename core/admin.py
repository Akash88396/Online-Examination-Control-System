from django.contrib import admin
from .models import Subject, Question, Exam, ExamSubmission, QuestionResponse, ProctorLog, Notification


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'department', 'faculty', 'is_active', 'question_count']
    list_filter = ['is_active', 'department']
    search_fields = ['code', 'name']


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['id', 'question_text', 'subject', 'question_type', 'difficulty', 'marks', 'is_active']
    list_filter = ['question_type', 'difficulty', 'subject', 'is_active']
    search_fields = ['question_text']


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ['exam_id', 'title', 'subject', 'faculty', 'start_time', 'status', 'proctoring_mode']
    list_filter = ['status', 'proctoring_mode']
    search_fields = ['title', 'exam_id']
    date_hierarchy = 'start_time'


@admin.register(ExamSubmission)
class ExamSubmissionAdmin(admin.ModelAdmin):
    list_display = ['student', 'exam', 'status', 'obtained_marks', 'percentage', 'grade', 'is_passed']
    list_filter = ['status', 'is_passed']
    search_fields = ['student__email', 'exam__title']


@admin.register(ProctorLog)
class ProctorLogAdmin(admin.ModelAdmin):
    list_display = ['student', 'exam', 'event_type', 'severity', 'timestamp', 'is_reviewed']
    list_filter = ['severity', 'event_type', 'is_reviewed']
    search_fields = ['student__email']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['user', 'title', 'notif_type', 'is_read', 'created_at']
    list_filter = ['notif_type', 'is_read']


from .models import QuestionFlag, FaceSnapshot

@admin.register(QuestionFlag)
class QuestionFlagAdmin(admin.ModelAdmin):
    list_display = ('question', 'submission', 'reason', 'is_resolved', 'flagged_at')
    list_filter = ('reason', 'is_resolved')
    search_fields = ('question__question_text', 'submission__student__first_name')
    actions = ['mark_resolved']

    def mark_resolved(self, request, queryset):
        queryset.update(is_resolved=True, resolved_by=request.user)
    mark_resolved.short_description = 'Mark selected flags as resolved'


@admin.register(FaceSnapshot)
class FaceSnapshotAdmin(admin.ModelAdmin):
    list_display = ('submission', 'event_type', 'confidence', 'taken_at')
    list_filter = ('event_type',)

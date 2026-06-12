from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import date


# ── Subject / Course ──────────────────────────────────────────────────────────
class Subject(models.Model):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=200)
    department = models.CharField(max_length=100, blank=True)
    credits = models.PositiveIntegerField(default=3)
    description = models.TextField(blank=True)
    faculty = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='taught_subjects'
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['code']

    def question_count(self):
        return self.questions.count()

    def exam_count(self):
        return self.exams.count()

    def __str__(self):
        return f"{self.code} — {self.name}"


# ── Question Bank ─────────────────────────────────────────────────────────────
class Question(models.Model):
    TYPE = [('mcq', 'MCQ'), ('tf', 'True/False'), ('short', 'Short Answer'), ('long', 'Long Answer')]
    DIFFICULTY = [('easy', 'Easy'), ('medium', 'Medium'), ('hard', 'Hard')]

    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='questions')
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='questions')
    question_text = models.TextField()
    question_type = models.CharField(max_length=10, choices=TYPE, default='mcq')
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY, default='medium')
    marks = models.PositiveIntegerField(default=2)
    # For MCQ
    option_a = models.CharField(max_length=500, blank=True)
    option_b = models.CharField(max_length=500, blank=True)
    option_c = models.CharField(max_length=500, blank=True)
    option_d = models.CharField(max_length=500, blank=True)
    correct_answer = models.CharField(max_length=500, blank=True)
    explanation = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def type_badge(self):
        return {'mcq': 'b-scheduled', 'tf': 'b-warn', 'short': 'b-pass', 'long': 'b-pass'}.get(self.question_type, '')

    def difficulty_badge(self):
        return {'easy': 'b-pass', 'medium': 'b-warn', 'hard': 'b-fail'}.get(self.difficulty, '')

    def __str__(self):
        return f"Q{self.pk}: {self.question_text[:60]}"


# ── Exam ──────────────────────────────────────────────────────────────────────
class Exam(models.Model):
    STATUS = [('draft','Draft'),('scheduled','Scheduled'),('live','Live'),('completed','Completed'),('cancelled','Cancelled')]
    PROCTOR = [('none','None'),('ai','AI Only'),('live','Live Only'),('ai_live','AI + Live')]

    exam_id = models.CharField(max_length=20, unique=True)
    title = models.CharField(max_length=300)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='exams')
    faculty = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_exams')
    questions = models.ManyToManyField(Question, blank=True, related_name='exams')
    duration_minutes = models.PositiveIntegerField(default=120)
    total_marks = models.PositiveIntegerField(default=100)
    pass_marks = models.PositiveIntegerField(default=40)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    status = models.CharField(max_length=15, choices=STATUS, default='scheduled')
    proctoring_mode = models.CharField(max_length=10, choices=PROCTOR, default='ai')
    instructions = models.TextField(blank=True)
    randomize_questions = models.BooleanField(default=True)
    show_results_immediately = models.BooleanField(default=False)
    allowed_students = models.ManyToManyField(User, blank=True, related_name='allowed_exams')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-start_time']

    def save(self, *args, **kwargs):
        if not self.exam_id:
            import random
            self.exam_id = f'EX-{random.randint(100, 999)}'
        super().save(*args, **kwargs)

    def is_live(self):
        now = timezone.now()
        return self.start_time <= now <= self.end_time and self.status == 'live'

    def student_count(self):
        return self.submissions.values('student').distinct().count()

    def proctor_label(self):
        return dict(self.PROCTOR).get(self.proctoring_mode, '')

    def status_badge(self):
        return {'live': 'b-live', 'scheduled': 'b-scheduled', 'completed': 'b-completed',
                'draft': 'b-warn', 'cancelled': 'b-fail'}.get(self.status, '')

    def __str__(self):
        return f"{self.exam_id}: {self.title}"


# ── Exam Submission ───────────────────────────────────────────────────────────
class ExamSubmission(models.Model):
    STATUS = [('started','Started'),('submitted','Submitted'),('auto_submitted','Auto Submitted'),('absent','Absent')]

    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='submissions')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='submissions')
    started_at = models.DateTimeField(null=True, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default='started')
    total_marks = models.PositiveIntegerField(default=0)
    obtained_marks = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    grade = models.CharField(max_length=5, blank=True)
    is_passed = models.BooleanField(default=False)
    violation_count = models.PositiveIntegerField(default=0)
    face_verified = models.BooleanField(default=False)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ['-submitted_at']
        unique_together = ['exam', 'student']

    def compute_grade(self):
        pct = float(self.percentage)
        if pct >= 90: return 'O'
        if pct >= 80: return 'A+'
        if pct >= 70: return 'A'
        if pct >= 60: return 'B+'
        if pct >= 50: return 'B'
        if pct >= 40: return 'C'
        return 'F'

    def __str__(self):
        return f"{self.student.get_full_name()} — {self.exam.title}"


class QuestionResponse(models.Model):
    submission = models.ForeignKey(ExamSubmission, on_delete=models.CASCADE, related_name='responses')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    answer_given = models.TextField(blank=True)
    is_correct = models.BooleanField(null=True, blank=True)
    marks_awarded = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    time_spent_seconds = models.PositiveIntegerField(default=0)
    is_flagged = models.BooleanField(default=False)

    class Meta:
        unique_together = ['submission', 'question']


# ── Proctor Log ───────────────────────────────────────────────────────────────
class ProctorLog(models.Model):
    SEVERITY = [('low','Low'),('medium','Medium'),('high','High'),('critical','Critical')]
    EVENT_TYPE = [
        ('face_missing','Face Missing'), ('multiple_faces','Multiple Faces'),
        ('tab_switch','Tab Switch'), ('screen_blur','Screen Blur'),
        ('noise_detected','Noise Detected'), ('object_detected','Suspicious Object'),
        ('phone_detected','Phone Detected'), ('look_away','Looking Away'),
        ('face_verified','Face Verified'), ('exam_started','Exam Started'),
    ]

    submission = models.ForeignKey(ExamSubmission, on_delete=models.CASCADE, related_name='proctor_logs', null=True, blank=True)
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='proctor_logs')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='proctor_logs')
    event_type = models.CharField(max_length=30, choices=EVENT_TYPE)
    severity = models.CharField(max_length=10, choices=SEVERITY, default='low')
    description = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    is_reviewed = models.BooleanField(default=False)
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_logs')

    class Meta:
        ordering = ['-timestamp']

    def severity_badge(self):
        return {'critical': 'b-fail', 'high': 'b-fail', 'medium': 'b-warn', 'low': 'b-pass'}.get(self.severity, '')

    def __str__(self):
        return f"{self.student.get_full_name()} — {self.event_type} — {self.timestamp.strftime('%H:%M')}"


# ── Notification ──────────────────────────────────────────────────────────────
class Notification(models.Model):
    TYPE = [('exam','Exam'),('result','Result'),('proctor','Proctoring'),('system','System'),('announcement','Announcement')]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=200)
    message = models.TextField()
    notif_type = models.CharField(max_length=20, choices=TYPE, default='system')
    is_read = models.BooleanField(default=False)
    link = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def type_icon(self):
        return {'exam':'📋','result':'📊','proctor':'🔍','system':'⚙️','announcement':'📢'}.get(self.notif_type,'ℹ️')

    def time_ago(self):
        delta = timezone.now() - self.created_at
        s = int(delta.total_seconds())
        if s < 60: return f"{s}s ago"
        if s < 3600: return f"{s//60}m ago"
        if s < 86400: return f"{s//3600}h ago"
        return f"{delta.days}d ago"

    def __str__(self):
        return f"{self.user.get_full_name()} — {self.title}"


# ── Question Flag (student marks question for review) ─────────────────────────
class QuestionFlag(models.Model):
    REASON = [
        ('unclear', 'Question Unclear'),
        ('error', 'Possible Error'),
        ('review', 'Need to Review Later'),
        ('other', 'Other'),
    ]
    submission   = models.ForeignKey(ExamSubmission, on_delete=models.CASCADE, related_name='flags')
    question     = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='flags')
    reason       = models.CharField(max_length=20, choices=REASON, default='review')
    note         = models.CharField(max_length=300, blank=True)
    flagged_at   = models.DateTimeField(auto_now_add=True)
    is_resolved  = models.BooleanField(default=False)
    resolved_by  = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='resolved_flags')
    resolved_at  = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ['submission', 'question']
        ordering = ['-flagged_at']

    def reason_badge(self):
        return {'error': 'b-fail', 'unclear': 'b-warn', 'review': 'b-scheduled', 'other': 'b-pass'}.get(self.reason, '')

    def __str__(self):
        return f"Flag: {self.submission.student.get_full_name()} → Q{self.question.id}"


# ── Face Snapshot (captured during exam for audit) ────────────────────────────
class FaceSnapshot(models.Model):
    submission  = models.ForeignKey(ExamSubmission, on_delete=models.CASCADE, related_name='face_snapshots')
    image_b64   = models.TextField()          # base64 JPEG stored compactly
    event_type  = models.CharField(max_length=30, default='periodic')
    confidence  = models.FloatField(default=0.0)
    taken_at    = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-taken_at']

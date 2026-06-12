from datetime import date, timedelta
from django.db.models import Avg, Count, Sum, Q
from django.utils import timezone


def get_admin_stats():
    from core.models import Exam, Subject, Question, ExamSubmission, ProctorLog
    from django.contrib.auth.models import User

    total_students = User.objects.filter(profile__role='student').count()
    total_faculty = User.objects.filter(profile__role='faculty').count()
    total_exams = Exam.objects.count()
    live_exams = Exam.objects.filter(status='live').count()
    total_subjects = Subject.objects.filter(is_active=True).count()
    total_questions = Question.objects.filter(is_active=True).count()
    pending_violations = ProctorLog.objects.filter(is_reviewed=False, severity__in=['high', 'critical']).count()
    recent_submissions = ExamSubmission.objects.filter(status='submitted').count()

    return {
        'total_students': total_students,
        'total_faculty': total_faculty,
        'total_exams': total_exams,
        'live_exams': live_exams,
        'total_subjects': total_subjects,
        'total_questions': total_questions,
        'pending_violations': pending_violations,
        'recent_submissions': recent_submissions,
    }


def get_faculty_stats(faculty_user):
    from core.models import Exam, Question, ExamSubmission

    my_exams = Exam.objects.filter(faculty=faculty_user)
    live_exams = my_exams.filter(status='live').count()
    total_exams = my_exams.count()
    my_questions = Question.objects.filter(created_by=faculty_user).count()
    total_submissions = ExamSubmission.objects.filter(exam__faculty=faculty_user, status='submitted').count()

    return {
        'live_exams': live_exams,
        'total_exams': total_exams,
        'my_questions': my_questions,
        'total_submissions': total_submissions,
    }


def get_student_stats(student_user):
    from core.models import Exam, ExamSubmission, Notification

    now = timezone.now()
    upcoming = Exam.objects.filter(
        Q(allowed_students=student_user) | Q(allowed_students__isnull=True),
        start_time__gt=now, status='scheduled'
    ).count()
    completed = ExamSubmission.objects.filter(student=student_user, status='submitted').count()
    avg_score = ExamSubmission.objects.filter(
        student=student_user, status='submitted'
    ).aggregate(avg=Avg('percentage'))['avg'] or 0
    unread = Notification.objects.filter(user=student_user, is_read=False).count()

    return {
        'upcoming_exams': upcoming,
        'completed_exams': completed,
        'avg_score': round(float(avg_score), 1),
        'unread_notifications': unread,
    }


def assign_grade(percentage):
    pct = float(percentage)
    if pct >= 90: return 'O'
    if pct >= 80: return 'A+'
    if pct >= 70: return 'A'
    if pct >= 60: return 'B+'
    if pct >= 50: return 'B'
    if pct >= 40: return 'C'
    return 'F'

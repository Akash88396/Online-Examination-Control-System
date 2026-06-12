import json
from datetime import timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET
from django.core.paginator import Paginator
from django.db.models import Q, Avg, Count, Sum
from django.utils import timezone

from .models import Subject, Question, Exam, ExamSubmission, QuestionResponse, ProctorLog, Notification
from .utils import get_admin_stats, get_faculty_stats, get_student_stats, assign_grade
from accounts.views import role_required


def home_view(request):
    if request.user.is_authenticated:
        role = getattr(getattr(request.user, 'profile', None), 'role', 'student')
        return redirect({'admin': 'admin_dashboard', 'faculty': 'faculty_dashboard', 'student': 'student_dashboard'}.get(role, 'login'))
    return render(request, 'public/index.html', {
        'total_exams': Exam.objects.count(),
        'total_students': User.objects.filter(profile__role='student').count(),
        'total_faculty': User.objects.filter(profile__role='faculty').count(),
    })


# ═══════════════════════════════════════════════════════════════════════════════
# ADMIN PORTAL
# ═══════════════════════════════════════════════════════════════════════════════

@role_required('admin')
def admin_dashboard(request):
    stats = get_admin_stats()
    recent_exams = Exam.objects.select_related('subject', 'faculty').order_by('-created_at')[:6]
    recent_submissions = ExamSubmission.objects.select_related('student', 'exam').order_by('-submitted_at')[:8]
    violations = ProctorLog.objects.filter(severity__in=['high', 'critical']).select_related('student', 'exam').order_by('-timestamp')[:5]
    return render(request, 'admin_portal/dashboard.html', {
        **stats,
        'recent_exams': recent_exams,
        'recent_submissions': recent_submissions,
        'violations': violations,
    })


@role_required('admin')
def admin_users(request):
    role_f = request.GET.get('role', '')
    q = request.GET.get('q', '')
    dept_f = request.GET.get('dept', '')
    qs = User.objects.select_related('profile').exclude(is_superuser=True).order_by('profile__role', 'first_name')
    if role_f:
        qs = qs.filter(profile__role=role_f)
    if q:
        qs = qs.filter(Q(first_name__icontains=q)|Q(last_name__icontains=q)|Q(email__icontains=q))
    if dept_f:
        qs = qs.filter(profile__department__icontains=dept_f)
    paginator = Paginator(qs, 15)
    page = paginator.get_page(request.GET.get('page', 1))
    return render(request, 'admin_portal/users.html', {'users': page, 'role_f': role_f, 'q': q, 'dept_f': dept_f})


@role_required('admin')
def admin_faculty_management(request):
    faculty = User.objects.filter(profile__role='faculty').select_related('profile').annotate(
        exam_count=Count('created_exams'), q_count=Count('questions')
    ).order_by('first_name')
    q = request.GET.get('q', '')
    if q:
        faculty = faculty.filter(Q(first_name__icontains=q)|Q(last_name__icontains=q)|Q(email__icontains=q))
    return render(request, 'admin_portal/faculty_management.html', {'faculty': faculty, 'q': q})


@role_required('admin')
def admin_subjects(request):
    subjects = Subject.objects.select_related('faculty').annotate(
        q_count=Count('questions'), ex_count=Count('exams')
    ).order_by('code')
    q = request.GET.get('q', '')
    if q:
        subjects = subjects.filter(Q(name__icontains=q)|Q(code__icontains=q))
    return render(request, 'admin_portal/subjects.html', {'subjects': subjects, 'q': q,
        'faculty_list': User.objects.filter(profile__role='faculty')})


@role_required('admin')
def admin_exams(request):
    status_f = request.GET.get('status', '')
    q = request.GET.get('q', '')
    qs = Exam.objects.select_related('subject', 'faculty').annotate(sub_count=Count('submissions')).order_by('-start_time')
    if status_f:
        qs = qs.filter(status=status_f)
    if q:
        qs = qs.filter(Q(title__icontains=q)|Q(exam_id__icontains=q)|Q(subject__name__icontains=q))
    paginator = Paginator(qs, 15)
    page = paginator.get_page(request.GET.get('page', 1))
    return render(request, 'admin_portal/exams.html', {
        'exams': page, 'status_f': status_f, 'q': q,
        'status_choices': Exam.STATUS,
        'live_count': Exam.objects.filter(status='live').count(),
    })


@role_required('admin')
def admin_qbank(request):
    subj_f = request.GET.get('subject', '')
    type_f = request.GET.get('type', '')
    diff_f = request.GET.get('difficulty', '')
    q = request.GET.get('q', '')
    qs = Question.objects.select_related('subject', 'created_by').filter(is_active=True).order_by('-created_at')
    if subj_f:
        qs = qs.filter(subject_id=subj_f)
    if type_f:
        qs = qs.filter(question_type=type_f)
    if diff_f:
        qs = qs.filter(difficulty=diff_f)
    if q:
        qs = qs.filter(question_text__icontains=q)
    paginator = Paginator(qs, 20)
    page = paginator.get_page(request.GET.get('page', 1))
    return render(request, 'admin_portal/qbank.html', {
        'questions': page, 'subj_f': subj_f, 'type_f': type_f, 'diff_f': diff_f, 'q': q,
        'subjects': Subject.objects.filter(is_active=True),
        'type_choices': Question.TYPE,
        'diff_choices': Question.DIFFICULTY,
    })


@role_required('admin')
def admin_results(request):
    exam_f = request.GET.get('exam', '')
    q = request.GET.get('q', '')
    qs = ExamSubmission.objects.select_related('student', 'exam__subject').filter(status='submitted').order_by('-submitted_at')
    if exam_f:
        qs = qs.filter(exam_id=exam_f)
    if q:
        qs = qs.filter(Q(student__first_name__icontains=q)|Q(student__last_name__icontains=q))
    avg_pct = qs.aggregate(a=Avg('percentage'))['a'] or 0
    pass_rate = qs.filter(is_passed=True).count()
    paginator = Paginator(qs, 15)
    page = paginator.get_page(request.GET.get('page', 1))
    return render(request, 'admin_portal/results.html', {
        'submissions': page, 'exam_f': exam_f, 'q': q,
        'exams': Exam.objects.filter(status__in=['completed', 'live']).order_by('-start_time'),
        'avg_pct': round(float(avg_pct), 1),
        'pass_rate': pass_rate,
        'total': qs.count(),
    })


@role_required('admin')
def admin_proctor(request):
    exam_f = request.GET.get('exam', '')
    severity_f = request.GET.get('severity', '')
    qs = ProctorLog.objects.select_related('student', 'exam').order_by('-timestamp')
    if exam_f:
        qs = qs.filter(exam_id=exam_f)
    if severity_f:
        qs = qs.filter(severity=severity_f)
    paginator = Paginator(qs, 20)
    page = paginator.get_page(request.GET.get('page', 1))
    return render(request, 'admin_portal/proctor.html', {
        'logs': page, 'exam_f': exam_f, 'severity_f': severity_f,
        'exams': Exam.objects.order_by('-start_time'),
        'severity_choices': ProctorLog.SEVERITY,
        'critical_count': ProctorLog.objects.filter(severity='critical', is_reviewed=False).count(),
    })


@role_required('admin')
def admin_analytics(request):
    submissions = ExamSubmission.objects.filter(status='submitted')
    avg_score = submissions.aggregate(a=Avg('percentage'))['a'] or 0
    pass_rate = submissions.filter(is_passed=True).count()
    total = submissions.count()
    fail_rate = total - pass_rate

    # Per subject averages
    subject_stats = Subject.objects.annotate(
        avg_pct=Avg('exams__submissions__percentage'),
        total_sub=Count('exams__submissions')
    ).filter(total_sub__gt=0).order_by('-avg_pct')[:8]

    # Exam performance over time (last 8 exams)
    recent_exams = Exam.objects.filter(status='completed').order_by('-start_time')[:8]

    return render(request, 'admin_portal/analytics.html', {
        'avg_score': round(float(avg_score), 1),
        'pass_rate': pass_rate,
        'fail_rate': fail_rate,
        'total_submissions': total,
        'subject_stats': subject_stats,
        'recent_exams': recent_exams,
        'total_violations': ProctorLog.objects.count(),
    })


# ═══════════════════════════════════════════════════════════════════════════════
# FACULTY PORTAL
# ═══════════════════════════════════════════════════════════════════════════════

@role_required('faculty')
def faculty_dashboard(request):
    stats = get_faculty_stats(request.user)
    my_exams = Exam.objects.filter(faculty=request.user).select_related('subject').order_by('-start_time')[:6]
    recent_results = ExamSubmission.objects.filter(
        exam__faculty=request.user, status='submitted'
    ).select_related('student', 'exam').order_by('-submitted_at')[:6]
    return render(request, 'faculty_portal/dashboard.html', {
        **stats,
        'my_exams': my_exams,
        'recent_results': recent_results,
    })


@role_required('faculty')
def faculty_create_exam(request):
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        subject_id = request.POST.get('subject')
        duration = int(request.POST.get('duration_minutes', 120))
        total_marks = int(request.POST.get('total_marks', 100))
        pass_marks = int(request.POST.get('pass_marks', 40))
        start_time = request.POST.get('start_time')
        end_time = request.POST.get('end_time')
        proctor = request.POST.get('proctoring_mode', 'ai')
        instructions = request.POST.get('instructions', '')
        randomize = 'randomize_questions' in request.POST

        subject = get_object_or_404(Subject, id=subject_id)
        exam = Exam.objects.create(
            title=title, subject=subject, faculty=request.user,
            duration_minutes=duration, total_marks=total_marks, pass_marks=pass_marks,
            start_time=start_time, end_time=end_time,
            proctoring_mode=proctor, instructions=instructions,
            randomize_questions=randomize, status='scheduled',
        )
        # Add selected questions
        q_ids = request.POST.getlist('question_ids')
        if q_ids:
            exam.questions.set(Question.objects.filter(id__in=q_ids))

        messages.success(request, f'Exam "{title}" created successfully.')
        return redirect('faculty_dashboard')

    subjects = Subject.objects.filter(is_active=True, faculty=request.user)
    questions = Question.objects.filter(subject__faculty=request.user, is_active=True).select_related('subject')
    return render(request, 'faculty_portal/create_exam.html', {
        'subjects': subjects,
        'questions': questions,
        'proctor_choices': Exam.PROCTOR,
        'tomorrow': (timezone.now() + timedelta(days=1)).strftime('%Y-%m-%dT%H:%M'),
    })


@role_required('faculty')
def faculty_monitor(request):
    exam_f = request.GET.get('exam', '')
    my_live_exams = Exam.objects.filter(faculty=request.user, status='live')
    selected_exam = None
    live_submissions = []
    violations = []
    if exam_f:
        selected_exam = get_object_or_404(Exam, id=exam_f, faculty=request.user)
        live_submissions = ExamSubmission.objects.filter(exam=selected_exam).select_related('student').order_by('student__first_name')
        violations = ProctorLog.objects.filter(exam=selected_exam).select_related('student').order_by('-timestamp')[:20]
    elif my_live_exams.exists():
        selected_exam = my_live_exams.first()
        live_submissions = ExamSubmission.objects.filter(exam=selected_exam).select_related('student')
        violations = ProctorLog.objects.filter(exam=selected_exam).select_related('student').order_by('-timestamp')[:20]
    # Flagged questions for selected exam
    from .models import QuestionFlag
    flagged_questions = []
    flagged_count = 0
    if selected_exam:
        flagged_questions = QuestionFlag.objects.filter(
            submission__exam=selected_exam, is_resolved=False
        ).select_related('question', 'submission__student').order_by('-flagged_at')[:20]
        flagged_count = QuestionFlag.objects.filter(
            submission__exam__faculty=request.user, is_resolved=False).count()

    return render(request, 'faculty_portal/monitor.html', {
        'my_exams': my_live_exams,
        'selected_exam': selected_exam,
        'live_submissions': live_submissions,
        'violations': violations,
        'all_exams': Exam.objects.filter(faculty=request.user).order_by('-start_time'),
        'flagged_questions': flagged_questions,
        'flagged_count': flagged_count,
    })


@role_required('faculty')
def faculty_qbank(request):
    q = request.GET.get('q', '')
    subj_f = request.GET.get('subject', '')
    qs = Question.objects.filter(created_by=request.user, is_active=True).select_related('subject').order_by('-created_at')
    if q:
        qs = qs.filter(question_text__icontains=q)
    if subj_f:
        qs = qs.filter(subject_id=subj_f)
    paginator = Paginator(qs, 20)
    page = paginator.get_page(request.GET.get('page', 1))
    return render(request, 'faculty_portal/qbank.html', {
        'questions': page, 'q': q, 'subj_f': subj_f,
        'subjects': Subject.objects.filter(faculty=request.user, is_active=True),
        'type_choices': Question.TYPE,
        'diff_choices': Question.DIFFICULTY,
    })


@role_required('faculty')
def faculty_results(request):
    exam_f = request.GET.get('exam', '')
    qs = ExamSubmission.objects.filter(exam__faculty=request.user, status='submitted').select_related('student', 'exam').order_by('-submitted_at')
    if exam_f:
        qs = qs.filter(exam_id=exam_f)
    avg_pct = qs.aggregate(a=Avg('percentage'))['a'] or 0
    paginator = Paginator(qs, 15)
    page = paginator.get_page(request.GET.get('page', 1))
    return render(request, 'faculty_portal/results.html', {
        'submissions': page, 'exam_f': exam_f,
        'my_exams': Exam.objects.filter(faculty=request.user).order_by('-start_time'),
        'avg_pct': round(float(avg_pct), 1),
    })


# ═══════════════════════════════════════════════════════════════════════════════
# STUDENT PORTAL
# ═══════════════════════════════════════════════════════════════════════════════

@role_required('student')
def student_dashboard(request):
    stats = get_student_stats(request.user)
    now = timezone.now()
    upcoming_exams = Exam.objects.filter(
        Q(allowed_students=request.user) | Q(allowed_students__isnull=True),
        start_time__gt=now, status='scheduled'
    ).select_related('subject', 'faculty').order_by('start_time')[:5]
    recent_results = ExamSubmission.objects.filter(
        student=request.user, status='submitted'
    ).select_related('exam__subject').order_by('-submitted_at')[:5]
    live_exams = Exam.objects.filter(status='live').select_related('subject')[:3]
    return render(request, 'student_portal/dashboard.html', {
        **stats,
        'upcoming_exams': upcoming_exams,
        'recent_results': recent_results,
        'live_exams': live_exams,
    })


@role_required('student')
def student_exam(request, exam_id=None):
    if exam_id:
        exam = get_object_or_404(Exam, id=exam_id)
    else:
        exam = Exam.objects.filter(status='live').first()
        if not exam:
            messages.info(request, 'No live exams at the moment.')
            return redirect('student_dashboard')

    # Get or create submission
    submission, created = ExamSubmission.objects.get_or_create(
        exam=exam, student=request.user,
        defaults={'started_at': timezone.now(), 'total_marks': exam.total_marks}
    )
    if submission.status == 'submitted':
        return redirect('student_results')

    # Lock question order in session on first load so refresh doesn't reshuffle
    session_key = f'exam_{exam_id}_qids'
    if created or session_key not in request.session:
        questions = list(exam.questions.filter(is_active=True))
        if exam.randomize_questions:
            import random
            random.shuffle(questions)
        request.session[session_key] = [q.id for q in questions]
    else:
        q_ids = request.session[session_key]
        q_map  = {q.id: q for q in exam.questions.filter(is_active=True)}
        questions = [q_map[qid] for qid in q_ids if qid in q_map]

    if request.method == 'POST':
        # Save answers
        for q in questions:
            ans = request.POST.get(f'q_{q.id}', '')
            resp, _ = QuestionResponse.objects.get_or_create(submission=submission, question=q)
            resp.answer_given = ans
            if q.question_type in ('mcq', 'tf'):
                resp.is_correct = (ans.strip().lower() == q.correct_answer.strip().lower())
                resp.marks_awarded = q.marks if resp.is_correct else 0
            resp.save()

        # Calculate result
        total_obtained = QuestionResponse.objects.filter(submission=submission).aggregate(t=Sum('marks_awarded'))['t'] or 0
        pct = (float(total_obtained) / exam.total_marks * 100) if exam.total_marks else 0
        submission.obtained_marks = total_obtained
        submission.percentage = round(pct, 2)
        submission.is_passed = pct >= exam.pass_marks
        submission.grade = assign_grade(pct)
        submission.status = 'submitted'
        submission.submitted_at = timezone.now()
        submission.save()

        Notification.objects.create(
            user=request.user, title='Exam Submitted',
            message=f'You submitted "{exam.title}". Your score: {total_obtained}/{exam.total_marks} ({pct:.1f}%)',
            notif_type='result'
        )
        request.session.pop(f'exam_{exam_id}_qids', None)
        messages.success(request, 'Exam submitted successfully!')
        return redirect('student_results')

    return render(request, 'student_portal/exam.html', {
        'exam': exam, 'questions': questions,
        'submission': submission,
        'question_count': len(questions),
    })


@role_required('student')
def student_faceauth(request):
    profile = request.user.profile
    if request.method == 'POST':
        profile.face_registered = True
        # Also persist snapshot if submitted via the hidden form field
        snapshot_b64 = request.POST.get('snapshot_b64', '')
        if snapshot_b64:
            profile.face_snapshot = snapshot_b64[:50000]
        profile.save()
        Notification.objects.create(
            user=request.user, title='Face Authentication Registered',
            message='Your face has been successfully registered for AI proctoring.',
            notif_type='system'
        )
        messages.success(request, 'Face authentication registered successfully!')
        return redirect('student_dashboard')
    return render(request, 'student_portal/faceauth.html', {'profile': profile})


@role_required('student')
def student_history(request):
    submissions = ExamSubmission.objects.filter(
        student=request.user
    ).select_related('exam__subject', 'exam__faculty').order_by('-submitted_at')
    return render(request, 'student_portal/history.html', {'submissions': submissions})


@role_required('student')
def student_notifications(request):
    notifs = request.user.notifications.all()
    unread = notifs.filter(is_read=False).count()
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    paginator = Paginator(notifs, 20)
    page = paginator.get_page(request.GET.get('page', 1))
    return render(request, 'student_portal/notifications.html', {
        'notifications': page, 'unread_count': unread
    })


@role_required('student')
def student_results(request):
    submissions = ExamSubmission.objects.filter(
        student=request.user, status='submitted'
    ).select_related('exam__subject').order_by('-submitted_at')
    avg = submissions.aggregate(a=Avg('percentage'))['a'] or 0
    best = submissions.order_by('-percentage').first()
    return render(request, 'student_portal/results.html', {
        'submissions': submissions,
        'avg_score': round(float(avg), 1),
        'best_submission': best,
    })


# ═══════════════════════════════════════════════════════════════════════════════
# JSON APIs
# ═══════════════════════════════════════════════════════════════════════════════

@login_required
@require_POST
def api_add_question(request):
    if request.user.profile.role not in ('admin', 'faculty'):
        return JsonResponse({'status': 'error'}, status=403)
    data = json.loads(request.body)
    subject = get_object_or_404(Subject, id=data.get('subject_id'))
    q = Question.objects.create(
        subject=subject,
        created_by=request.user,
        question_text=data.get('question_text', ''),
        question_type=data.get('question_type', 'mcq'),
        difficulty=data.get('difficulty', 'medium'),
        marks=int(data.get('marks', 2)),
        option_a=data.get('option_a', ''),
        option_b=data.get('option_b', ''),
        option_c=data.get('option_c', ''),
        option_d=data.get('option_d', ''),
        correct_answer=data.get('correct_answer', ''),
        explanation=data.get('explanation', ''),
    )
    return JsonResponse({'status': 'ok', 'id': q.id, 'text': q.question_text[:60]})


@login_required
@require_POST
def api_delete_question(request, q_id):
    if request.user.profile.role not in ('admin', 'faculty'):
        return JsonResponse({'status': 'error'}, status=403)
    q = get_object_or_404(Question, id=q_id)
    q.is_active = False
    q.save()
    return JsonResponse({'status': 'ok'})


@login_required
@require_POST
def api_update_exam_status(request, exam_id):
    if request.user.profile.role != 'admin':
        return JsonResponse({'status': 'error'}, status=403)
    data = json.loads(request.body)
    exam = get_object_or_404(Exam, id=exam_id)
    new_status = data.get('status', exam.status)
    exam.status = new_status
    exam.save()
    if new_status == 'live':
        students = User.objects.filter(profile__role='student')
        notifs = [Notification(user=s, title=f'Exam Now LIVE: {exam.title}',
            message=f'{exam.subject.name} exam has started. Please join immediately.',
            notif_type='exam') for s in students]
        Notification.objects.bulk_create(notifs)
    return JsonResponse({'status': 'ok', 'new_status': new_status})


@login_required
@require_POST
def api_add_subject(request):
    if request.user.profile.role != 'admin':
        return JsonResponse({'status': 'error'}, status=403)
    data = json.loads(request.body)
    faculty_id = data.get('faculty_id')
    faculty = User.objects.filter(id=faculty_id).first()
    s = Subject.objects.create(
        code=data.get('code', '').upper(),
        name=data.get('name', ''),
        department=data.get('department', ''),
        credits=int(data.get('credits', 3)),
        faculty=faculty,
    )
    return JsonResponse({'status': 'ok', 'id': s.id, 'name': s.name})


@login_required
@require_POST
def api_mark_violation_reviewed(request, log_id):
    if request.user.profile.role not in ('admin', 'faculty'):
        return JsonResponse({'status': 'error'}, status=403)
    log = get_object_or_404(ProctorLog, id=log_id)
    log.is_reviewed = True
    log.reviewed_by = request.user
    log.save()
    return JsonResponse({'status': 'ok'})


@login_required
def api_unread_count(request):
    count = request.user.notifications.filter(is_read=False).count()
    return JsonResponse({'count': count})


@login_required
@require_POST
def api_add_user(request):
    if request.user.profile.role != 'admin':
        return JsonResponse({'status': 'error'}, status=403)
    data = json.loads(request.body)
    email = data.get('email', '').strip().lower()
    if User.objects.filter(email=email).exists():
        return JsonResponse({'status': 'error', 'message': 'Email already exists'}, status=400)
    user = User.objects.create_user(
        username=email, email=email,
        first_name=data.get('first_name', ''),
        last_name=data.get('last_name', ''),
        password=data.get('password', 'ExamCtrl@123'),
    )
    p = user.profile
    p.role = data.get('role', 'student')
    p.department = data.get('department', '')
    p.phone = data.get('phone', '')
    if p.role == 'student':
        p.roll_number = data.get('roll_number') or None
        p.year_of_study = int(data.get('year_of_study', 1))
    elif p.role == 'faculty':
        p.designation = data.get('designation', '')
        p.employee_id = data.get('employee_id', '')
    p.save()
    return JsonResponse({'status': 'ok', 'id': user.id, 'name': user.get_full_name()})


# ═══════════════════════════════════════════════════════════════════════════════
# FACE PROCTORING  +  QUESTION FLAG  APIs
# ═══════════════════════════════════════════════════════════════════════════════

from .models import QuestionFlag, FaceSnapshot


@login_required
@require_POST
def api_log_proctor_event(request):
    """Called by face-api.js on the exam page to log a violation."""
    data = json.loads(request.body)
    exam_id      = data.get('exam_id')
    event_type   = data.get('event_type', 'face_missing')
    severity     = data.get('severity', 'medium')
    description  = data.get('description', '')
    snapshot_b64 = data.get('snapshot', '')     # base64 image (optional)

    exam = get_object_or_404(Exam, id=exam_id)
    submission = ExamSubmission.objects.filter(exam=exam, student=request.user).first()

    log = ProctorLog.objects.create(
        submission=submission,
        exam=exam,
        student=request.user,
        event_type=event_type,
        severity=severity,
        description=description,
    )

    # Persist snapshot if provided
    if snapshot_b64 and submission:
        FaceSnapshot.objects.create(
            submission=submission,
            image_b64=snapshot_b64[:50000],      # cap to ~37 KB
            event_type=event_type,
            confidence=float(data.get('confidence', 0.0)),
        )

    # Increment violation counter on submission
    if submission and severity in ('high', 'critical'):
        ExamSubmission.objects.filter(pk=submission.pk).update(
            violation_count=models.F('violation_count') + 1
        )

    return JsonResponse({'status': 'ok', 'log_id': log.id})


@login_required
@require_POST
def api_save_face_registration(request):
    """Stores face-registration snapshot (base64) during faceauth."""
    data = json.loads(request.body)
    snapshot_b64 = data.get('snapshot', '')
    if snapshot_b64:
        profile = request.user.profile
        profile.face_registered = True
        profile.face_snapshot = snapshot_b64[:50000]
        profile.save()
    return JsonResponse({'status': 'ok'})


@login_required
@require_POST
def api_flag_question(request, q_id):
    """Toggle a question flag during exam (student only)."""
    if request.user.profile.role != 'student':
        return JsonResponse({'status': 'error'}, status=403)
    data     = json.loads(request.body)
    exam_id  = data.get('exam_id')
    reason   = data.get('reason', 'review')
    note     = data.get('note', '')

    exam = get_object_or_404(Exam, id=exam_id)
    question = get_object_or_404(Question, id=q_id)
    submission = get_object_or_404(ExamSubmission, exam=exam, student=request.user)

    flag, created = QuestionFlag.objects.get_or_create(
        submission=submission, question=question,
        defaults={'reason': reason, 'note': note}
    )
    if not created:
        # Toggle: remove flag if already flagged
        flag.delete()
        return JsonResponse({'status': 'unflagged', 'flagged': False})

    # Also mark QuestionResponse
    QuestionResponse.objects.filter(submission=submission, question=question).update(is_flagged=True)
    return JsonResponse({'status': 'flagged', 'flagged': True, 'flag_id': flag.id})


@login_required
def api_get_exam_flags(request, exam_id):
    """Return all flagged questions for an exam (faculty/admin)."""
    if request.user.profile.role not in ('admin', 'faculty'):
        return JsonResponse({'status': 'error'}, status=403)
    exam = get_object_or_404(Exam, id=exam_id)
    flags = QuestionFlag.objects.filter(
        submission__exam=exam, is_resolved=False
    ).select_related('question', 'submission__student').values(
        'id', 'question__id', 'question__question_text',
        'submission__student__first_name', 'submission__student__last_name',
        'reason', 'note', 'flagged_at', 'is_resolved'
    )
    return JsonResponse({'status': 'ok', 'flags': list(flags)})


@login_required
@require_POST
def api_resolve_flag(request, flag_id):
    """Mark a question flag as resolved (faculty/admin)."""
    if request.user.profile.role not in ('admin', 'faculty'):
        return JsonResponse({'status': 'error'}, status=403)
    flag = get_object_or_404(QuestionFlag, id=flag_id)
    flag.is_resolved = True
    flag.resolved_by = request.user
    flag.resolved_at = timezone.now()
    flag.save()
    QuestionResponse.objects.filter(
        submission=flag.submission, question=flag.question
    ).update(is_flagged=False)
    return JsonResponse({'status': 'ok'})


@login_required
def faculty_flagged_questions(request):
    """Faculty page: all flagged questions across their exams."""
    if request.user.profile.role not in ('admin', 'faculty'):
        return redirect('login')
    exam_f = request.GET.get('exam', '')
    qs = QuestionFlag.objects.filter(
        submission__exam__faculty=request.user
    ).select_related('question__subject', 'submission__student', 'submission__exam')
    if exam_f:
        qs = qs.filter(submission__exam_id=exam_f)
    show_resolved = request.GET.get('resolved', '') == '1'
    if not show_resolved:
        qs = qs.filter(is_resolved=False)
    my_exams = Exam.objects.filter(faculty=request.user).order_by('-start_time')
    return render(request, 'faculty_portal/flagged_questions.html', {
        'flags': qs, 'exam_f': exam_f, 'my_exams': my_exams,
        'show_resolved': show_resolved,
        'total_flags': qs.count(),
        'unresolved': QuestionFlag.objects.filter(
            submission__exam__faculty=request.user, is_resolved=False).count(),
    })

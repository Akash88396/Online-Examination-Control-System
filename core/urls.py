from django.urls import path
from . import views

urlpatterns = [
    path('', views.home_view, name='home'),

    # Admin
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/users/', views.admin_users, name='admin_users'),
    path('admin/faculty/', views.admin_faculty_management, name='admin_faculty'),
    path('admin/subjects/', views.admin_subjects, name='admin_subjects'),
    path('admin/exams/', views.admin_exams, name='admin_exams'),
    path('admin/qbank/', views.admin_qbank, name='admin_qbank'),
    path('admin/results/', views.admin_results, name='admin_results'),
    path('admin/proctor/', views.admin_proctor, name='admin_proctor'),
    path('admin/analytics/', views.admin_analytics, name='admin_analytics'),

    # Faculty
    path('faculty/dashboard/', views.faculty_dashboard, name='faculty_dashboard'),
    path('faculty/create-exam/', views.faculty_create_exam, name='faculty_create_exam'),
    path('faculty/monitor/', views.faculty_monitor, name='faculty_monitor'),
    path('faculty/qbank/', views.faculty_qbank, name='faculty_qbank'),
    path('faculty/results/', views.faculty_results, name='faculty_results'),
    path('faculty/flagged/', views.faculty_flagged_questions, name='faculty_flagged'),

    # Student
    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),
    path('student/exam/', views.student_exam, name='student_exam'),
    path('student/exam/<int:exam_id>/', views.student_exam, name='student_exam_id'),
    path('student/faceauth/', views.student_faceauth, name='student_faceauth'),
    path('student/history/', views.student_history, name='student_history'),
    path('student/notifications/', views.student_notifications, name='student_notifications'),
    path('student/results/', views.student_results, name='student_results'),

    # APIs — existing
    path('api/question/add/', views.api_add_question, name='api_add_question'),
    path('api/question/<int:q_id>/delete/', views.api_delete_question, name='api_delete_question'),
    path('api/exam/<int:exam_id>/status/', views.api_update_exam_status, name='api_update_exam_status'),
    path('api/subject/add/', views.api_add_subject, name='api_add_subject'),
    path('api/proctor/<int:log_id>/review/', views.api_mark_violation_reviewed, name='api_mark_reviewed'),
    path('api/unread/', views.api_unread_count, name='api_unread'),
    path('api/user/add/', views.api_add_user, name='api_add_user'),

    # APIs — NEW
    path('api/proctor/log/', views.api_log_proctor_event, name='api_log_proctor'),
    path('api/face/register/', views.api_save_face_registration, name='api_face_register'),
    path('api/question/<int:q_id>/flag/', views.api_flag_question, name='api_flag_question'),
    path('api/exam/<int:exam_id>/flags/', views.api_get_exam_flags, name='api_get_flags'),
    path('api/flag/<int:flag_id>/resolve/', views.api_resolve_flag, name='api_resolve_flag'),
]

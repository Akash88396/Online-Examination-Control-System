from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from .models import UserProfile


def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')
        role = request.POST.get('role', 'student')
        try:
            user_obj = User.objects.get(email=email)
            user = authenticate(request, username=user_obj.username, password=password)
            if user and hasattr(user, 'profile') and user.profile.role == role:
                login(request, user)
                return redirect({
                    'admin': 'admin_dashboard',
                    'faculty': 'faculty_dashboard',
                    'student': 'student_dashboard'
                }.get(role, 'home'))
            elif user:
                messages.error(request, f'This account is not a {role} account.')
            else:
                messages.error(request, 'Invalid email or password.')
        except User.DoesNotExist:
            messages.error(request, 'No account found with this email.')
    return render(request, 'accounts/login.html', {
        'selected_role': request.GET.get('role', 'student')
    })


def logout_view(request):
    logout(request)
    return redirect('login')


def register_view(request):
    """Student self-registration."""
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        roll = request.POST.get('roll_number', '').strip()
        dept = request.POST.get('department', '').strip()
        year = request.POST.get('year_of_study', '1')
        password = request.POST.get('password', '')
        confirm = request.POST.get('confirm_password', '')

        if password != confirm:
            messages.error(request, 'Passwords do not match.')
        elif User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
        elif roll and UserProfile.objects.filter(roll_number=roll).exists():
            messages.error(request, 'Roll number already in use.')
        else:
            user = User.objects.create_user(
                username=email, email=email,
                first_name=first_name, last_name=last_name,
                password=password,
            )
            p = user.profile
            p.role = 'student'
            p.roll_number = roll or None
            p.department = dept
            p.year_of_study = int(year) if year else 1
            p.save()
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            return redirect('student_dashboard')
    return render(request, 'accounts/register.html')


@login_required
@require_POST
def update_profile(request):
    user = request.user
    user.first_name = request.POST.get('first_name', user.first_name)
    user.last_name = request.POST.get('last_name', user.last_name)
    user.save()
    p = user.profile
    p.phone = request.POST.get('phone', p.phone)
    p.department = request.POST.get('department', p.department)
    if 'avatar' in request.FILES:
        p.avatar = request.FILES['avatar']
    p.save()
    return JsonResponse({'status': 'ok', 'message': 'Profile updated'})


def role_required(role):
    def decorator(view_func):
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            if not hasattr(request.user, 'profile') or request.user.profile.role != role:
                messages.error(request, f'Access denied. {role.title()} portal only.')
                return redirect('home')
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator

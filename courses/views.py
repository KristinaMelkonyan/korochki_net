from django.db.models import Q
from django.utils import timezone
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import IntegrityError
from .forms import RegisterForm, ApplicationForm
from .models import Application, Course, Profile
from django.contrib.auth.models import User

def register_view(request):
    """Регистрация"""
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, '✅ Регистрация успешна!')
            return redirect('applications')
    else:
        form = RegisterForm()
    return render(request, 'courses/register.html', {'form': form})

def login_view(request):
    """Вход"""
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            messages.success(request, f'👋 Добро пожаловать, {username}!')
            
            # Если это админ - перенаправляем в админку Django
            if user.is_staff or user.is_superuser:
                return redirect('/admin/')
            else:
                return redirect('applications')
        else:
            messages.error(request, '❌ Неверный логин или пароль')
    return render(request, 'courses/login.html')

def logout_view(request):
    """Выход"""
    logout(request)
    messages.info(request, '👋 До свидания!')
    return redirect('login')

@login_required
def applications_view(request):
    """Список заявок пользователя"""
    if request.method == 'POST':
        application_id = request.POST.get('application_id')
        review_text = request.POST.get('review')
        
        if application_id and review_text:
            application = get_object_or_404(Application, id=application_id, user=request.user)
            
            # Проверяем, можно ли оставить отзыв
            if application.status == 'completed' and not application.review:
                application.review = review_text
                application.review_created_at = timezone.now()
                application.save()
                messages.success(request, '✅ Спасибо за ваш отзыв!')
            else:
                messages.error(request, '❌ Нельзя оставить отзыв для этой заявки')
        
        return redirect('applications')
    
    apps = Application.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'courses/applications.html', {'applications': apps})

@login_required
def create_application_view(request):
    """Создание заявки - УПРОЩЕННАЯ ВЕРСИЯ"""
    
    # Создаем курсы, если их нет
    if Course.objects.count() == 0:
        Course.objects.create(name='Основы алгоритмизации и программирования')
        Course.objects.create(name='Основы веб-дизайна')
        Course.objects.create(name='Основы проектирования баз данных')
    
    if request.method == 'POST':
        # Создаем форму с данными POST
        form = ApplicationForm(request.POST)
        
        if form.is_valid():
            try:
                # Создаем объект заявки, но не сохраняем в БД
                application = form.save(commit=False)
                # ЯВНО УСТАНАВЛИВАЕМ пользователя из request
                application.user = request.user
                # Теперь сохраняем в БД
                application.save()
                
                messages.success(request, f'✅ Заявка на курс "{application.course.name}" успешно создана!')
                return redirect('applications')
                
            except IntegrityError:
                messages.error(request, '❌ Вы уже подавали заявку на этот курс!')
            except Exception as e:
                messages.error(request, f'❌ Ошибка: {str(e)}')
        else:
            # Если форма невалидна, показываем ошибки
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'❌ {error}')
    else:
        # GET запрос - показываем пустую форму
        form = ApplicationForm()
    
    # Получаем список курсов, на которые пользователь уже подал заявки
    applied_course_ids = Application.objects.filter(
        user=request.user
    ).values_list('course_id', flat=True)
    
    # Получаем доступные курсы (исключаем те, на которые уже есть заявки)
    available_courses = Course.objects.exclude(id__in=applied_course_ids)
    
    return render(request, 'courses/create_application.html', {
        'form': form,
        'now': timezone.now(),
        'available_courses': available_courses,
    })

def admin_panel_view(request):
    """Панель администратора - перенаправляем на стандартную админку"""
    return redirect('/admin/')

def slider_view(request):
    """Главная страница со слайдером"""
    return render(request, 'courses/slider.html')

def reviews_view(request):
    """Страница со всеми отзывами"""
    # Получаем все заявки с отзывами
    reviews = Application.objects.filter(
        ~Q(review__isnull=True),
        ~Q(review='')
    ).select_related('user', 'user__profile', 'course').order_by('-review_created_at', '-created_at')
    
    # Статистика
    total_reviews = reviews.count()
    
    # Получаем уникальные курсы
    unique_courses = set()
    for review in reviews:
        unique_courses.add(review.course.name)
    
    courses_with_reviews = len(unique_courses)
    
    # Группировка по курсам
    reviews_by_course = {}
    for review in reviews:
        course_name = review.course.name
        if course_name not in reviews_by_course:
            reviews_by_course[course_name] = []
        reviews_by_course[course_name].append(review)
    
    context = {
        'reviews': reviews,
        'total_reviews': total_reviews,
        'courses_with_reviews': courses_with_reviews,
        'reviews_by_course': reviews_by_course,
    }
    return render(request, 'courses/reviews.html', context)
from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin
from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.http import HttpResponse
from django.contrib import messages
from django.urls import path
from .models import Profile, Course, Application
import csv
import re

# Кастомная валидация
def validate_phone(value):
    if not re.match(r'^8\(\d{3}\)\d{3}-\d{2}-\d{2}$', value):
        raise ValidationError('Телефон должен быть в формате 8(XXX)XXX-XX-XX')

def validate_full_name(value):
    if not re.match(r'^[а-яА-ЯёЁ\s]+$', value):
        raise ValidationError('ФИО должно содержать только кириллицу и пробелы')

# Форма для профиля
class ProfileForm(forms.ModelForm):
    phone = forms.CharField(
        validators=[validate_phone],
        widget=forms.TextInput(attrs={'placeholder': '8(999)123-45-67'}),
        label='Телефон',
        required=False
    )
    full_name = forms.CharField(
        validators=[validate_full_name],
        widget=forms.TextInput(attrs={'placeholder': 'Иванов Иван Иванович'}),
        label='ФИО',
        required=False
    )
    
    class Meta:
        model = Profile
        fields = '__all__'

# Инлайн профиля
class ProfileInline(admin.StackedInline):
    model = Profile
    form = ProfileForm
    can_delete = False
    verbose_name = 'Профиль'
    verbose_name_plural = 'Профиль пользователя'
    classes = ['collapse']
    
    fieldsets = (
        ('Контактная информация', {
            'fields': ('phone', 'full_name', 'created_at'),
            'classes': ('wide',)
        }),
    )
    readonly_fields = ('created_at',)

# Класс CustomUserAdmin
class CustomUserAdmin(UserAdmin):
    inlines = (ProfileInline,)
    
    list_display = ('username', 'email', 'get_full_name', 'get_phone', 'get_status_icon', 'date_joined')
    list_filter = ('is_active', 'is_staff', 'is_superuser', 'date_joined')
    search_fields = ('username', 'email', 'profile__full_name', 'profile__phone')
    ordering = ('-date_joined',)
    
    fieldsets = (
        ('Авторизация', {
            'fields': ('username', 'password'),
            'classes': ('wide',)
        }),
        ('Личная информация', {
            'fields': ('first_name', 'last_name', 'email'),
            'classes': ('wide',)
        }),
        ('Права доступа', {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
            'classes': ('wide',)
        }),
        ('Важные даты', {
            'fields': ('last_login', 'date_joined'),
            'classes': ('collapse',)
        }),
    )
    
    add_fieldsets = (
        ('Создание нового пользователя', {
            'classes': ('wide',),
            'fields': ('username', 'email', 'password1', 'password2'),
        }),
    )
    
    def get_full_name(self, obj):
        try:
            return obj.profile.full_name
        except:
            return '—'
    get_full_name.short_description = 'ФИО'
    get_full_name.admin_order_field = 'profile__full_name'
    
    def get_phone(self, obj):
        try:
            return obj.profile.phone
        except:
            return '—'
    get_phone.short_description = 'Телефон'
    get_phone.admin_order_field = 'profile__phone'
    
    def get_status_icon(self, obj):
        if obj.is_active:
            return '✅ Активен'
        return '❌ Неактивен'
    get_status_icon.short_description = 'Статус'
    
    actions = ['activate_users', 'deactivate_users']
    
    def activate_users(self, request, queryset):
        count = queryset.update(is_active=True)
        self.message_user(request, f'✅ Активировано пользователей: {count}', messages.SUCCESS)
    activate_users.short_description = 'Активировать выбранных пользователей'
    
    def deactivate_users(self, request, queryset):
        count = queryset.update(is_active=False)
        self.message_user(request, f'❌ Деактивировано пользователей: {count}', messages.WARNING)
    deactivate_users.short_description = 'Деактивировать выбранных пользователей'

# Форма для курса
class CourseForm(forms.ModelForm):
    name = forms.CharField(
        min_length=3,
        max_length=200,
        error_messages={
            'min_length': 'Название должно быть не менее 3 символов',
            'max_length': 'Название должно быть не более 200 символов',
            'required': 'Название обязательно'
        },
        label='Название курса',
        widget=forms.TextInput(attrs={'placeholder': 'Например: Python-разработчик'})
    )
    
    class Meta:
        model = Course
        fields = '__all__'
    
    def clean_name(self):
        name = self.cleaned_data['name']
        if Course.objects.filter(name__iexact=name).exclude(id=self.instance.id).exists():
            raise ValidationError('Курс с таким названием уже существует')
        return name

# Админка для курса
class CourseAdmin(admin.ModelAdmin):
    form = CourseForm
    
    list_display = ('id', 'name', 'applications_count', 'created_at')
    list_display_links = ('id', 'name')
    list_filter = ('created_at',)
    search_fields = ('name',)
    ordering = ('-created_at',)
    readonly_fields = ('created_at',)
    
    fieldsets = (
        ('Информация о курсе', {
            'fields': ('name', 'created_at'),
            'classes': ('wide',)
        }),
    )
    
    def applications_count(self, obj):
        count = obj.application_set.count()
        return f'📝 {count} заявок'
    applications_count.short_description = 'Количество заявок'
    
    actions = ['duplicate_course']
    
    def duplicate_course(self, request, queryset):
        count = 0
        for course in queryset:
            Course.objects.create(name=f'{course.name} (копия)')
            count += 1
        self.message_user(request, f'✅ Скопировано курсов: {count}', messages.SUCCESS)
    duplicate_course.short_description = '📋 Создать копию курса'

# Форма для заявки
class ApplicationForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = '__all__'
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'review_created_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'review': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Текст отзыва...'}),
        }
    
    def clean_start_date(self):
        start_date = self.cleaned_data['start_date']
        if start_date < timezone.now().date():
            raise ValidationError('Дата начала не может быть в прошлом')
        return start_date
    
    def clean_review(self):
        review = self.cleaned_data.get('review')
        status = self.cleaned_data.get('status')
        
        if review and status != 'completed':
            raise ValidationError('Отзыв можно оставить только для завершенных курсов')
        return review

# Админка для заявки
class ApplicationAdmin(admin.ModelAdmin):
    form = ApplicationForm
    
    list_display = ('id', 'get_user_info', 'get_course_name', 'start_date', 'get_status_badge', 'has_review', 'created_at')
    list_display_links = ('id', 'get_user_info')
    list_filter = ('status', 'payment_method', 'created_at', 'start_date', 'course')
    search_fields = ('user__username', 'user__profile__full_name', 'user__email', 'course__name', 'review')
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'review_created_at')
    list_per_page = 20
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('user', 'course', 'start_date', 'payment_method', 'status'),
            'classes': ('wide',)
        }),
        ('Отзыв', {
            'fields': ('review', 'review_created_at'),
            'classes': ('wide',),
            'description': '⭐ Отзыв можно оставить только после завершения курса'
        }),
        ('Даты', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    def get_user_info(self, obj):
        try:
            return f'👤 {obj.user.username} | {obj.user.profile.full_name}'
        except:
            return f'👤 {obj.user.username}'
    get_user_info.short_description = 'Пользователь'
    get_user_info.admin_order_field = 'user__username'
    
    def get_course_name(self, obj):
        return f'📚 {obj.course.name}'
    get_course_name.short_description = 'Курс'
    get_course_name.admin_order_field = 'course__name'
    
    def get_status_badge(self, obj):
        status_icons = {
            'new': '🟡',
            'in_progress': '🔵',
            'completed': '🟢',
        }
        return f'{status_icons.get(obj.status, "⚪")} {obj.get_status_display()}'
    get_status_badge.short_description = 'Статус'
    get_status_badge.admin_order_field = 'status'
    
    def has_review(self, obj):
        return bool(obj.review)
    has_review.short_description = 'Отзыв'
    has_review.boolean = True
    
    actions = ['mark_as_new', 'mark_as_in_progress', 'mark_as_completed', 'export_as_csv']
    
    def mark_as_new(self, request, queryset):
        count = queryset.update(status='new')
        self.message_user(request, f'✅ Отмечено как "Новые": {count}', messages.SUCCESS)
    mark_as_new.short_description = '🟡 Отметить как "Новые"'
    
    def mark_as_in_progress(self, request, queryset):
        count = queryset.update(status='in_progress')
        self.message_user(request, f'✅ Отмечено как "В процессе": {count}', messages.SUCCESS)
    mark_as_in_progress.short_description = '🔵 Отметить как "В процессе"'
    
    def mark_as_completed(self, request, queryset):
        count = queryset.update(status='completed')
        self.message_user(request, f'✅ Отмечено как "Завершенные": {count}', messages.SUCCESS)
    mark_as_completed.short_description = '🟢 Отметить как "Завершенные"'
    
    def export_as_csv(self, request, queryset):
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="zayavki.csv"'
        response.write('\ufeff'.encode('utf8'))
        
        writer = csv.writer(response)
        writer.writerow(['ID', 'Пользователь', 'Курс', 'Дата начала', 'Статус', 'Отзыв', 'Дата создания'])
        
        for app in queryset:
            writer.writerow([
                app.id,
                app.user.username,
                app.course.name,
                app.start_date.strftime('%d.%m.%Y'),
                app.get_status_display(),
                app.review or '',
                app.created_at.strftime('%d.%m.%Y %H:%M')
            ])
        
        self.message_user(request, f'✅ Экспортировано заявок: {queryset.count()}', messages.SUCCESS)
        return response
    export_as_csv.short_description = '📊 Экспортировать в CSV'

# Админка для профиля
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'full_name', 'phone', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('user__username', 'full_name', 'phone')
    readonly_fields = ('created_at',)
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('user', 'full_name', 'phone')
        }),
        ('Даты', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )

# Регистрируем все модели в стандартной админке Django
admin.site.unregister(User)  # Сначала отменяем стандартную регистрацию User
admin.site.register(User, CustomUserAdmin)
admin.site.register(Course, CourseAdmin)
admin.site.register(Application, ApplicationAdmin)
admin.site.register(Profile, ProfileAdmin)
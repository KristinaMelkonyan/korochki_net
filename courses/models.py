from django.db import models
from django.contrib.auth.models import User
from django.core.validators import RegexValidator

class Profile(models.Model):
    """Профиль пользователя"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, verbose_name='Пользователь')
    phone = models.CharField(max_length=18, verbose_name='Телефон')
    full_name = models.CharField(max_length=150, verbose_name='ФИО')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата регистрации')

    class Meta:
        verbose_name = 'Профиль'
        verbose_name_plural = 'Профили'

    def __str__(self):
        return self.full_name

class Course(models.Model):
    """Курс"""
    name = models.CharField(max_length=200, verbose_name='Название курса')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    
    class Meta:
        verbose_name = 'Курс'
        verbose_name_plural = 'Курсы'

    def __str__(self):
        return self.name

class Application(models.Model):
    rating = models.PositiveSmallIntegerField(
        choices=[(i, f'{i} звезд') for i in range(1, 6)],
        null=True,
        blank=True,
        verbose_name='Оценка'
    )
    
    """Заявка на курс"""
    STATUS_NEW = 'new'
    STATUS_IN_PROGRESS = 'in_progress'
    STATUS_COMPLETED = 'completed'
    
    STATUS_CHOICES = [
        (STATUS_NEW, '🟡 Новая'),
        (STATUS_IN_PROGRESS, '🔵 Идет обучение'),
        (STATUS_COMPLETED, '🟢 Обучение завершено'),
    ]
    
    PAYMENT_CASH = 'cash'
    PAYMENT_TRANSFER = 'transfer'
    
    PAYMENT_CHOICES = [
        (PAYMENT_CASH, '💵 Наличными'),
        (PAYMENT_TRANSFER, '📱 Перевод по телефону'),
        
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='Пользователь')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, verbose_name='Курс')
    start_date = models.DateField(verbose_name='Дата начала')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_CHOICES, verbose_name='Способ оплаты')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_NEW, verbose_name='Статус')
    review = models.TextField(blank=True, null=True, verbose_name='Отзыв')
    review_created_at = models.DateTimeField(blank=True, null=True, verbose_name='Дата отзыва')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    
    class Meta:
        verbose_name = 'Заявка'
        verbose_name_plural = 'Заявки'
        ordering = ['-created_at']
        unique_together = ['user', 'course']  # Запрещает повторные заявки

    def __str__(self):
        return f"Заявка #{self.id} - {self.user.username if self.user_id else 'Нет пользователя'} на курс {self.course.name}"
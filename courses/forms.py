from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
import re
from .models import Profile, Application, Course

class RegisterForm(UserCreationForm):
    """Форма регистрации"""
    username = forms.CharField(min_length=6, label='Логин')
    password1 = forms.CharField(min_length=8, label='Пароль', widget=forms.PasswordInput)
    password2 = forms.CharField(label='Подтверждение пароля', widget=forms.PasswordInput)
    email = forms.EmailField(label='Email')
    phone = forms.CharField(label='Телефон')
    full_name = forms.CharField(label='ФИО')
    
    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2', 'phone', 'full_name')
    
    def clean_username(self):
        username = self.cleaned_data['username']
        if not re.match(r'^[a-zA-Z0-9]+$', username):
            raise ValidationError('Только латиница и цифры')
        if User.objects.filter(username=username).exists():
            raise ValidationError('Логин уже занят')
        return username
    
    def clean_phone(self):
        phone = self.cleaned_data['phone']
        if not re.match(r'^8\(\d{3}\)\d{3}-\d{2}-\d{2}$', phone):
            raise ValidationError('Формат: 8(XXX)XXX-XX-XX')
        return phone
    
    def clean_full_name(self):
        full_name = self.cleaned_data['full_name']
        if not re.match(r'^[а-яА-ЯёЁ\s]+$', full_name):
            raise ValidationError('Только кириллица и пробелы')
        if len(full_name.strip().split()) < 2:
            raise ValidationError('Введите фамилию и имя')
        return full_name
    
    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(email=email).exists():
            raise ValidationError('Email уже зарегистрирован')
        return email
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            Profile.objects.create(
                user=user,
                phone=self.cleaned_data['phone'],
                full_name=self.cleaned_data['full_name']
            )
        return user

class ApplicationForm(forms.ModelForm):
    """Упрощенная форма заявки"""
    
    class Meta:
        model = Application
        fields = ['course', 'start_date', 'payment_method']
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'course': forms.Select(attrs={'class': 'form-control'}),
            'payment_method': forms.Select(attrs={'class': 'form-control'}),
        }
        labels = {
            'course': 'Выберите курс',
            'start_date': 'Дата начала',
            'payment_method': 'Способ оплаты',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['course'].empty_label = "Выберите курс"

class ReviewForm(forms.ModelForm):
    """Форма для отзыва с рейтингом"""
    
    class Meta:
        model = Application
        fields = ['review', 'rating']
        widgets = {
            'review': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Напишите ваш отзыв о курсе...'
            }),
            'rating': forms.RadioSelect(attrs={'class': 'rating-input'}),
        }
        labels = {
            'review': 'Ваш отзыв',
            'rating': 'Оценка',
        }
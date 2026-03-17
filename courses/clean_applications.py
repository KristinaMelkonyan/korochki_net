# clean_applications.py
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'korochki_project.settings')
django.setup()

from courses.models import Application

def clean_applications():
    count = Application.objects.count()
    print(f"Всего заявок: {count}")
    
    confirm = input(f"Удалить все {count} заявок? (y/n): ")
    
    if confirm.lower() == 'y':
        Application.objects.all().delete()
        print("✅ Все заявки удалены")
    else:
        print("Операция отменена")

if __name__ == '__main__':
    clean_applications()
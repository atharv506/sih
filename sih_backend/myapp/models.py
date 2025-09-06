from django.db import models

# Create your models here.
# myapp/models.py
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    USER_TYPES = (
        ('student', 'Student'),
        ('company', 'Company'),
    )
    user_type = models.CharField(max_length=20, choices=USER_TYPES)

    # extra fields (optional for hackathon)
    company_name = models.CharField(max_length=255, blank=True, null=True)
    student_college = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return f"{self.username} ({self.user_type})"

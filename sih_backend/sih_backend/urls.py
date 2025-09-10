"""
URL configuration for sih_backend project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from django.urls import path
from myapp import views


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/register/', views.register_user),
    path('api/login/', views.login_user),
    path('api/logout/', views.logout_user, name='logout-user'),
    path('api/protected/', views.protected_view),
    
    # Password reset URLs
    path('api/forgot-password/', views.forgot_password_request, name='forgot-password-request'),
    path('api/reset-password/', views.forgot_password_confirm, name='forgot-password-confirm'),
    path('api/validate-reset-token/', views.validate_reset_token, name='validate-reset-token'),
    
    path('resume/scan/', views.resume_scan, name='resume-scan'),
    path('api/recommend-project/', views.recommend_project, name='recommend-project'),
    path('api/internships/', views.top_internships, name='top-internships'),
    path('api/candidates/', views.show_candidates, name='show-candidates'),
]


# myapp/views.py
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.db import transaction
from rest_framework import status
from django.shortcuts import get_object_or_404

from .serializers import UserSerializer

User = get_user_model()

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def protected_view(request):
    return Response({"message": f"Hello {request.user.username}, you are logged in as {request.user.user_type}!"})

@api_view(['POST'])
@permission_classes([AllowAny])
def register_user(request):
    serializer = UserSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        return Response({"message": "User registered successfully!"}, status=201)
    return Response(serializer.errors, status=400)


@api_view(['POST'])
@permission_classes([AllowAny])
def login_user(request):
    username = request.data.get("username")
    password = request.data.get("password")
    user = authenticate(username=username, password=password)

    if user is not None:
        refresh = RefreshToken.for_user(user)
        return Response({
            "refresh": str(refresh),
            "access": str(refresh.access_token),
            "user_type": user.user_type,
        })
    return Response({"error": "Invalid Credentials"}, status=400)




##Frontend must send { "refresh": "<refresh_token>" }
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_user(request):
    try:
        refresh_token = request.data["refresh"]
        token = RefreshToken(refresh_token)
        token.blacklist()
        return Response({"message": "Logged out successfully"})
    except Exception as e:
        return Response({"error": str(e)}, status=400)


@api_view(['POST'])
@permission_classes([AllowAny])
def forgot_password_request(request):
    """
    Request password reset by email.
    Expected payload: {"email": "user@example.com"}
    """
    email = request.data.get('email')
    
    if not email:
        return Response(
            {"error": "Email is required"}, 
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        user = User.objects.get(email=email)
        
        # Generate password reset token
        token = default_token_generator.make_token(user)
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        
        # Create reset link (adjust the domain as needed)
        reset_link = f"{getattr(settings, 'FRONTEND_URL', 'http://localhost:3000')}/reset-password/{uid}/{token}/"
        
        # Email content
        subject = "Password Reset Request"
        html_message = render_to_string('password_reset_email.html', {
            'user': user,
            'reset_link': reset_link,
            'site_name': getattr(settings, 'SITE_NAME', 'SIH Platform'),
        })
        plain_message = strip_tags(html_message)
        
        # Send email
        try:
            send_mail(
                subject=subject,
                message=plain_message,
                from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@sihplatform.com'),
                recipient_list=[email],
                html_message=html_message,
                fail_silently=False,
            )
            return Response(
                {"message": "Password reset email sent successfully"}, 
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {"error": "Failed to send email. Please try again later."}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
            
    except User.DoesNotExist:
        # For security reasons, don't reveal if email exists or not
        return Response(
            {"message": "If an account with this email exists, you will receive a password reset email."}, 
            status=status.HTTP_200_OK
        )
    except Exception as e:
        return Response(
            {"error": "An error occurred. Please try again later."}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([AllowAny])
def forgot_password_confirm(request):
    """
    Confirm password reset with token and set new password.
    Expected payload: {
        "uid": "base64_encoded_user_id",
        "token": "password_reset_token",
        "new_password": "new_password",
        "confirm_password": "new_password"
    }
    """
    uid = request.data.get('uid')
    token = request.data.get('token')
    new_password = request.data.get('new_password')
    confirm_password = request.data.get('confirm_password')
    
    # Validate required fields
    if not all([uid, token, new_password, confirm_password]):
        return Response(
            {"error": "All fields are required (uid, token, new_password, confirm_password)"}, 
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Check password confirmation
    if new_password != confirm_password:
        return Response(
            {"error": "Passwords do not match"}, 
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Validate password strength (basic validation)
    if len(new_password) < 8:
        return Response(
            {"error": "Password must be at least 8 characters long"}, 
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        # Decode user ID
        user_id = force_str(urlsafe_base64_decode(uid))
        user = User.objects.get(pk=user_id)
        
        # Verify token
        if not default_token_generator.check_token(user, token):
            return Response(
                {"error": "Invalid or expired reset token"}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Reset password
        with transaction.atomic():
            user.set_password(new_password)
            user.save()
        
        return Response(
            {"message": "Password has been reset successfully"}, 
            status=status.HTTP_200_OK
        )
        
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        return Response(
            {"error": "Invalid reset link"}, 
            status=status.HTTP_400_BAD_REQUEST
        )
    except Exception as e:
        return Response(
            {"error": "An error occurred. Please try again later."}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([AllowAny])
def validate_reset_token(request):
    """
    Validate if a password reset token is still valid.
    Expected payload: {
        "uid": "base64_encoded_user_id",
        "token": "password_reset_token"
    }
    """
    uid = request.data.get('uid')
    token = request.data.get('token')
    
    if not uid or not token:
        return Response(
            {"error": "Both uid and token are required"}, 
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        user_id = force_str(urlsafe_base64_decode(uid))
        user = User.objects.get(pk=user_id)
        
        if default_token_generator.check_token(user, token):
            return Response(
                {"valid": True, "message": "Token is valid"}, 
                status=status.HTTP_200_OK
            )
        else:
            return Response(
                {"valid": False, "error": "Token is invalid or expired"}, 
                status=status.HTTP_400_BAD_REQUEST
            )
            
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        return Response(
            {"valid": False, "error": "Invalid reset link"}, 
            status=status.HTTP_400_BAD_REQUEST
        )
  


@api_view(['POST'])
@permission_classes([IsAuthenticated])

def resume_scan(request):
    file = request.FILES.get('resume')
    if not file:
        return Response({"error": "No resume uploaded"}, status=400)
    # TODO: Run your AI model here
    analysis = {
        "score": 85,
        "strengths": ["Strong Python skills", "Good projects"],
        "improvements": ["Add more leadership", "Include certifications"]
    }
    return Response(analysis)



@api_view(['POST'])
@permission_classes([IsAuthenticated])
def recommend_project(request):
    data = request.data

    # Case 1: User entered skills
    if "skills" in data:
        skills = data["skills"]  # e.g. ["python", "django", "ml"]
        # Simple dummy logic (replace with ML or rules later)
        recommendations = [
            {"title": "Build a Blog Platform", "reason": "Matches your Django + Python skills"},
            {"title": "ML Spam Classifier", "reason": "Uses ML + Python which you know"},
        ]
        return Response({"mode": "recommendation", "projects": recommendations})

    # Case 2: User entered project details
    elif "project_details" in data:
        project_text = data["project_details"]  # description entered by student
        # Dummy analysis (you can later add NLP/AI model)
        analysis = {
            "readiness_score": 75,
            "feedback": "Good start, but add authentication, deployment, and testing to make it real-world ready."
        }
        return Response({"mode": "analysis", "project_analysis": analysis})

    else:
        return Response({"error": "Provide either 'skills' or 'project_details'."}, status=400)



@api_view(['GET'])
@permission_classes([IsAuthenticated])
def top_internships(request):
    internships = [
        {"title": "ML Intern", "company": "Google", "location": "Remote"},
        {"title": "Web Dev Intern", "company": "Microsoft", "location": "Bangalore"}
    ]
    return Response(internships)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def show_candidates(request):
    if request.user.user_type != 'company':
        return Response({"error": "Only companies can view candidates."}, status=403)
    
    # Get required skills from request (comma-separated string)
    required_skills_input = request.data.get('required_skills', '')
    if required_skills_input:
        required_skills = [skill.strip().lower() for skill in required_skills_input.split(',')]
    else:
        required_skills = []
    
    # Mock candidate data (in real implementation, this would come from your database)
    all_candidates = [
        {
            "id": 1,
            "name": "Aarav Sharma",
            "qualification": "B.Tech, CS",
            "skills": ["react", "typescript", "git", "javascript", "html", "css"],
            "email": "aarav.sharma@example.com",
            "college": "IIT Delhi"
        },
        {
            "id": 2,
            "name": "Neha Rao",
            "qualification": "B.Tech, ECE",
            "skills": ["javascript", "react", "sql", "node.js", "mongodb"],
            "email": "neha.rao@example.com",
            "college": "NIT Trichy"
        },
        {
            "id": 3,
            "name": "Isha Kapoor",
            "qualification": "B.Sc, Data Science",
            "skills": ["python", "sql", "ml", "pandas", "numpy", "tensorflow"],
            "email": "isha.kapoor@example.com",
            "college": "Delhi University"
        },
        {
            "id": 4,
            "name": "Rohit Gupta",
            "qualification": "B.Tech, IT",
            "skills": ["java", "spring", "sql", "hibernate", "aws"],
            "email": "rohit.gupta@example.com",
            "college": "VIT Vellore"
        },
        {
            "id": 5,
            "name": "Priya Singh",
            "qualification": "MCA",
            "skills": ["react", "typescript", "redux", "node.js", "sql"],
            "email": "priya.singh@example.com",
            "college": "IGNOU"
        }
    ]
    
    # Filter and rank candidates based on skill match
    if required_skills:
        ranked_candidates = []
        for candidate in all_candidates:
            candidate_skills = [skill.lower() for skill in candidate['skills']]
            matched_skills = [skill for skill in required_skills if skill in candidate_skills]
            match_percentage = len(matched_skills) / len(required_skills) * 100 if required_skills else 0
            
            if matched_skills:  # Only include candidates with at least one matching skill
                candidate_with_score = candidate.copy()
                candidate_with_score['matched_skills'] = matched_skills
                candidate_with_score['match_percentage'] = round(match_percentage, 1)
                candidate_with_score['total_matched'] = len(matched_skills)
                ranked_candidates.append(candidate_with_score)
        
        # Sort by match percentage (highest first), then by total skills matched
        ranked_candidates.sort(key=lambda x: (x['match_percentage'], x['total_matched']), reverse=True)
        filtered_candidates = ranked_candidates[:10]  # Top 10 candidates
    else:
        # If no skills specified, return all candidates
        filtered_candidates = all_candidates[:10]
        for candidate in filtered_candidates:
            candidate['match_percentage'] = 0
            candidate['matched_skills'] = []
            candidate['total_matched'] = 0
    
    return Response({
        "required_skills": required_skills,
        "total_candidates_found": len(filtered_candidates),
        "candidates": filtered_candidates
    })

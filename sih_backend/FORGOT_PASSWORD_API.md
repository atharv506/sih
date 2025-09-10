# Forgot Password API Documentation

This document describes the forgot password functionality implemented in the SIH Platform backend.

## Overview

The forgot password feature consists of three main endpoints:
1. **Request Password Reset** - Send a password reset email
2. **Confirm Password Reset** - Reset password with token
3. **Validate Reset Token** - Check if a reset token is valid

## API Endpoints

### 1. Request Password Reset

**Endpoint:** `POST /api/forgot-password/`
**Permission:** AllowAny
**Description:** Sends a password reset email to the user

**Request Body:**
```json
{
    "email": "user@example.com"
}
```

**Responses:**

**Success (200):**
```json
{
    "message": "Password reset email sent successfully"
}
```

**Missing Email (400):**
```json
{
    "error": "Email is required"
}
```

**User Not Found (200):** *(For security, same response as success)*
```json
{
    "message": "If an account with this email exists, you will receive a password reset email."
}
```

**Email Send Error (500):**
```json
{
    "error": "Failed to send email. Please try again later."
}
```

### 2. Confirm Password Reset

**Endpoint:** `POST /api/reset-password/`
**Permission:** AllowAny
**Description:** Resets user password using the token from email

**Request Body:**
```json
{
    "uid": "base64_encoded_user_id",
    "token": "password_reset_token",
    "new_password": "newpassword123",
    "confirm_password": "newpassword123"
}
```

**Responses:**

**Success (200):**
```json
{
    "message": "Password has been reset successfully"
}
```

**Missing Fields (400):**
```json
{
    "error": "All fields are required (uid, token, new_password, confirm_password)"
}
```

**Password Mismatch (400):**
```json
{
    "error": "Passwords do not match"
}
```

**Weak Password (400):**
```json
{
    "error": "Password must be at least 8 characters long"
}
```

**Invalid Token (400):**
```json
{
    "error": "Invalid or expired reset token"
}
```

**Invalid Reset Link (400):**
```json
{
    "error": "Invalid reset link"
}
```

### 3. Validate Reset Token

**Endpoint:** `POST /api/validate-reset-token/`
**Permission:** AllowAny
**Description:** Checks if a password reset token is still valid

**Request Body:**
```json
{
    "uid": "base64_encoded_user_id",
    "token": "password_reset_token"
}
```

**Responses:**

**Valid Token (200):**
```json
{
    "valid": true,
    "message": "Token is valid"
}
```

**Invalid Token (400):**
```json
{
    "valid": false,
    "error": "Token is invalid or expired"
}
```

**Missing Fields (400):**
```json
{
    "error": "Both uid and token are required"
}
```

## Frontend Integration

### Step 1: Request Password Reset
```javascript
// Request password reset
const requestPasswordReset = async (email) => {
    try {
        const response = await fetch('/api/forgot-password/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ email })
        });
        
        const data = await response.json();
        if (response.ok) {
            alert(data.message);
        } else {
            alert(data.error);
        }
    } catch (error) {
        console.error('Error:', error);
    }
};
```

### Step 2: Handle Reset Link from Email
The reset link will have this format:
`http://localhost:3000/reset-password/{uid}/{token}/`

Extract `uid` and `token` from the URL parameters.

### Step 3: Validate Token (Optional)
```javascript
// Validate token before showing reset form
const validateToken = async (uid, token) => {
    try {
        const response = await fetch('/api/validate-reset-token/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ uid, token })
        });
        
        const data = await response.json();
        return data.valid;
    } catch (error) {
        console.error('Error:', error);
        return false;
    }
};
```

### Step 4: Reset Password
```javascript
// Reset password
const resetPassword = async (uid, token, newPassword, confirmPassword) => {
    try {
        const response = await fetch('/api/reset-password/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                uid,
                token,
                new_password: newPassword,
                confirm_password: confirmPassword
            })
        });
        
        const data = await response.json();
        if (response.ok) {
            alert(data.message);
            // Redirect to login page
            window.location.href = '/login';
        } else {
            alert(data.error);
        }
    } catch (error) {
        console.error('Error:', error);
    }
};
```

## Email Configuration

### Development Setup
For development, emails are printed to the console. Check your Django server console to see the reset emails.

### Production Setup
Update the following settings in `settings.py`:

```python
# Email Configuration for Production
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'  # Your SMTP server
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'your-email@gmail.com'
EMAIL_HOST_PASSWORD = 'your-app-password'  # Use app password for Gmail
DEFAULT_FROM_EMAIL = 'SIH Platform <noreply@sihplatform.com>'

# Frontend URL (where users will be redirected)
FRONTEND_URL = 'https://your-domain.com'
SITE_NAME = 'SIH Platform'
```

## Security Features

1. **Token Expiration:** Reset tokens expire after 24 hours
2. **One-time Use:** Tokens are invalidated after successful password reset
3. **Email Privacy:** API doesn't reveal if an email exists in the system
4. **Password Validation:** Basic password strength validation (minimum 8 characters)
5. **Secure Token Generation:** Uses Django's built-in cryptographic token generator

## Email Template

The password reset email is styled with HTML and includes:
- Professional design with SIH Platform branding
- Clear reset button and backup link
- Security warnings and expiration notice
- Responsive design for mobile devices

## Testing

You can test the functionality using tools like Postman or curl:

```bash
# Request password reset
curl -X POST http://localhost:8000/api/forgot-password/ \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com"}'

# Reset password
curl -X POST http://localhost:8000/api/reset-password/ \
  -H "Content-Type: application/json" \
  -d '{
    "uid": "your_uid_here",
    "token": "your_token_here",
    "new_password": "newpassword123",
    "confirm_password": "newpassword123"
  }'
```

## Troubleshooting

1. **Email not sent:** Check email configuration in settings.py
2. **Template not found:** Ensure templates directory is in TEMPLATE_DIRS
3. **Token invalid:** Tokens expire after 24 hours, request a new reset
4. **CORS issues:** Add appropriate CORS headers for frontend integration

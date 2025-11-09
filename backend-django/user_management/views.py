from rest_framework import status, generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from .serializers import (
    UserRegistrationSerializer,
    UserLoginSerializer,
    EmailVerificationSerializer,
    ForgotPasswordSerializer,
    ResetPasswordSerializer,
    ResendOTPSerializer
)

User = get_user_model()


def get_tokens_for_user(user):
    """Generate JWT tokens for user"""
    refresh = RefreshToken.for_user(user)
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }


@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    """
    Register a new user
    
    Payload:
    {
        "full_name": "John Doe",
        "email": "john@example.com",
        "password": "securepassword123",
        "confirm_password": "securepassword123",
        "phone": "+1234567890" (optional)
    }
    """
    serializer = UserRegistrationSerializer(data=request.data)
    
    if serializer.is_valid():
        user = serializer.save()
        
        return Response({
            'message': 'Registration successful. Please check your email for verification code.',
            'user': {
                'id': user.id,
                'email': user.email,
                'full_name': user.full_name,
                'email_verified': user.email_verified
            }
        }, status=status.HTTP_201_CREATED)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    """
    Login user and return JWT tokens
    
    Payload:
    {
        "email": "john@example.com",
        "password": "securepassword123"
    }
    """
    serializer = UserLoginSerializer(data=request.data, context={'request': request})
    
    if serializer.is_valid():
        user = serializer.validated_data['user']
        tokens = get_tokens_for_user(user)
        
        return Response({
            'message': 'Login successful',
            'tokens': tokens,
            'user': {
                'id': user.id,
                'email': user.email,
                'full_name': user.full_name,
                'email_verified': user.email_verified,
                'phone': user.phone
            }
        }, status=status.HTTP_200_OK)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def verify_email(request):
    """
    Verify user email with OTP
    
    Payload:
    {
        "email": "john@example.com",
        "otp": "123456"
    }
    """
    serializer = EmailVerificationSerializer(data=request.data)
    
    if serializer.is_valid():
        user = serializer.verify_email()
        
        return Response({
            'message': 'Email verified successfully',
            'user': {
                'id': user.id,
                'email': user.email,
                'full_name': user.full_name,
                'email_verified': user.email_verified
            }
        }, status=status.HTTP_200_OK)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def forgot_password(request):
    """
    Request password reset OTP
    
    Payload:
    {
        "email": "john@example.com"
    }
    """
    serializer = ForgotPasswordSerializer(data=request.data)
    
    if serializer.is_valid():
        serializer.send_reset_otp()
        
        return Response({
            'message': 'Password reset code has been sent to your email.'
        }, status=status.HTTP_200_OK)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def reset_password(request):
    """
    Reset password with OTP
    
    Payload:
    {
        "email": "john@example.com",
        "otp": "123456",
        "new_password": "newsecurepassword123",
        "confirm_password": "newsecurepassword123"
    }
    """
    serializer = ResetPasswordSerializer(data=request.data)
    
    if serializer.is_valid():
        user = serializer.reset_password()
        tokens = get_tokens_for_user(user)
        
        return Response({
            'message': 'Password reset successful',
            'tokens': tokens,
            'user': {
                'id': user.id,
                'email': user.email,
                'full_name': user.full_name
            }
        }, status=status.HTTP_200_OK)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def resend_otp(request):
    """
    Resend OTP for email verification or password reset
    
    Payload:
    {
        "email": "john@example.com",
        "purpose": "email_verification" or "password_reset"
    }
    """
    serializer = ResendOTPSerializer(data=request.data)
    
    if serializer.is_valid():
        serializer.resend_otp()
        
        purpose = serializer.validated_data['purpose']
        message = 'Email verification code has been sent to your email.' if purpose == 'email_verification' else 'Password reset code has been sent to your email.'
        
        return Response({
            'message': message
        }, status=status.HTTP_200_OK)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

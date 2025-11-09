from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.utils import timezone
from .models import User, EmailOTP
from .utils import SESEmailService


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for user registration"""
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    confirm_password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )
    
    class Meta:
        model = User
        fields = ('full_name', 'email', 'password', 'confirm_password', 'phone')
        extra_kwargs = {
            'phone': {'required': False}
        }
    
    def validate(self, attrs):
        """Validate that passwords match"""
        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError({
                "confirm_password": "Password fields didn't match."
            })
        return attrs
    
    def validate_email(self, value):
        """Check if email already exists"""
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value
    
    def create(self, validated_data):
        """Create a new user and send OTP email"""
        validated_data.pop('confirm_password')
        password = validated_data.pop('password')
        
        # Generate username from email if not provided
        email = validated_data.get('email')
        username = email.split('@')[0]
        
        # Ensure username is unique
        base_username = username
        counter = 1
        while User.objects.filter(username=username).exists():
            username = f"{base_username}{counter}"
            counter += 1
        
        user = User.objects.create_user(
            username=username,
            password=password,
            **validated_data
        )
        
        # Generate and send OTP
        email_service = SESEmailService()
        email_otp = EmailOTP.generate_otp(email=email, purpose='email_verification')
        email_service.send_otp_email(email, email_otp.otp, purpose='email_verification')
        
        return user


class UserLoginSerializer(serializers.Serializer):
    """Serializer for user login"""
    email = serializers.EmailField(required=True)
    password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )
    
    def validate(self, attrs):
        """Validate user credentials"""
        email = attrs.get('email')
        password = attrs.get('password')
        
        if email and password:
            user = authenticate(request=self.context.get('request'), username=email, password=password)
            
            if not user:
                raise serializers.ValidationError('Invalid email or password.')
            
            if not user.is_active:
                raise serializers.ValidationError('User account is disabled.')
            
            attrs['user'] = user
        else:
            raise serializers.ValidationError('Must include "email" and "password".')
        
        return attrs


class EmailVerificationSerializer(serializers.Serializer):
    """Serializer for email verification with OTP"""
    email = serializers.EmailField(required=True)
    otp = serializers.CharField(required=True, max_length=6, min_length=6)
    
    def validate(self, attrs):
        """Validate OTP"""
        email = attrs.get('email')
        otp = attrs.get('otp')
        
        try:
            email_otp = EmailOTP.objects.filter(
                email=email,
                otp=otp,
                purpose='email_verification',
                is_used=False
            ).latest('created_at')
            
            if not email_otp.is_valid():
                raise serializers.ValidationError('OTP has expired. Please request a new one.')
            
            # Check if user exists
            try:
                user = User.objects.get(email=email)
            except User.DoesNotExist:
                raise serializers.ValidationError('User not found.')
            
            attrs['email_otp'] = email_otp
            attrs['user'] = user
            
        except EmailOTP.DoesNotExist:
            raise serializers.ValidationError('Invalid OTP.')
        
        return attrs
    
    def verify_email(self):
        """Mark email as verified and OTP as used"""
        user = self.validated_data['user']
        email_otp = self.validated_data['email_otp']
        
        user.email_verified = True
        user.save()
        
        email_otp.mark_as_used()
        
        return user


class ForgotPasswordSerializer(serializers.Serializer):
    """Serializer for forgot password request"""
    email = serializers.EmailField(required=True)
    
    def validate_email(self, value):
        """Check if user exists"""
        if not User.objects.filter(email=value).exists():
            raise serializers.ValidationError('No user found with this email address.')
        return value
    
    def send_reset_otp(self):
        """Generate and send password reset OTP"""
        email = self.validated_data['email']
        
        email_service = SESEmailService()
        email_otp = EmailOTP.generate_otp(email=email, purpose='password_reset')
        result = email_service.send_otp_email(email, email_otp.otp, purpose='password_reset')
        
        if not result['success']:
            raise serializers.ValidationError(f"Failed to send email: {result.get('error', 'Unknown error')}")
        
        return email_otp


class ResetPasswordSerializer(serializers.Serializer):
    """Serializer for password reset with OTP"""
    email = serializers.EmailField(required=True)
    otp = serializers.CharField(required=True, max_length=6, min_length=6)
    new_password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    confirm_password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )
    
    def validate(self, attrs):
        """Validate OTP and passwords"""
        if attrs['new_password'] != attrs['confirm_password']:
            raise serializers.ValidationError({
                "confirm_password": "Password fields didn't match."
            })
        
        email = attrs.get('email')
        otp = attrs.get('otp')
        
        try:
            email_otp = EmailOTP.objects.filter(
                email=email,
                otp=otp,
                purpose='password_reset',
                is_used=False
            ).latest('created_at')
            
            if not email_otp.is_valid():
                raise serializers.ValidationError('OTP has expired. Please request a new one.')
            
            try:
                user = User.objects.get(email=email)
            except User.DoesNotExist:
                raise serializers.ValidationError('User not found.')
            
            attrs['email_otp'] = email_otp
            attrs['user'] = user
            
        except EmailOTP.DoesNotExist:
            raise serializers.ValidationError('Invalid OTP.')
        
        return attrs
    
    def reset_password(self):
        """Reset user password and mark OTP as used"""
        user = self.validated_data['user']
        new_password = self.validated_data['new_password']
        email_otp = self.validated_data['email_otp']
        
        user.set_password(new_password)
        user.save()
        
        email_otp.mark_as_used()
        
        return user


class ResendOTPSerializer(serializers.Serializer):
    """Serializer for resending OTP"""
    email = serializers.EmailField(required=True)
    purpose = serializers.ChoiceField(
        choices=['email_verification', 'password_reset'],
        required=True
    )
    
    def validate(self, attrs):
        """Validate email and purpose"""
        email = attrs.get('email')
        purpose = attrs.get('purpose')
        
        if purpose == 'email_verification':
            if not User.objects.filter(email=email).exists():
                raise serializers.ValidationError('User not found.')
        elif purpose == 'password_reset':
            if not User.objects.filter(email=email).exists():
                raise serializers.ValidationError('User not found.')
        
        return attrs
    
    def resend_otp(self):
        """Resend OTP email"""
        email = self.validated_data['email']
        purpose = self.validated_data['purpose']
        
        email_service = SESEmailService()
        email_otp = EmailOTP.generate_otp(email=email, purpose=purpose)
        result = email_service.send_otp_email(email, email_otp.otp, purpose=purpose)
        
        if not result['success']:
            raise serializers.ValidationError(f"Failed to send email: {result.get('error', 'Unknown error')}")
        
        return email_otp


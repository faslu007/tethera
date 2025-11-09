from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from datetime import timedelta
import random
import string
from tethera_backend.base_model import BaseModel


class User(AbstractUser, BaseModel):
    full_name = models.CharField(max_length=255, blank=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    email_verified = models.BooleanField(default=False)
    
    # Remove email from required fields since we'll handle it separately
    email = models.EmailField(unique=True)
    username = models.CharField(max_length=150, unique=True, blank=True, null=True)
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name']
    
    class Meta:
        db_table = 'users'
        
    def __str__(self):
        return self.email or self.username


class EmailOTP(models.Model):
    """Model to store OTP for email verification"""
    email = models.EmailField()
    otp = models.CharField(max_length=6)
    purpose = models.CharField(max_length=50, default='email_verification')  # email_verification, password_reset
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'email_otps'
        indexes = [
            models.Index(fields=['email', 'purpose', 'is_used']),
        ]
    
    def __str__(self):
        return f"{self.email} - {self.otp}"
    
    @classmethod
    def generate_otp(cls, email, purpose='email_verification', expiry_minutes=10):
        """Generate a new OTP for the given email"""
        # Invalidate any existing unused OTPs for this email and purpose
        cls.objects.filter(
            email=email,
            purpose=purpose,
            is_used=False,
            expires_at__gt=timezone.now()
        ).update(is_used=True)
        
        # Generate 6-digit OTP
        otp = ''.join(random.choices(string.digits, k=6))
        
        # Create new OTP
        expires_at = timezone.now() + timedelta(minutes=expiry_minutes)
        email_otp = cls.objects.create(
            email=email,
            otp=otp,
            purpose=purpose,
            expires_at=expires_at
        )
        
        return email_otp
    
    def is_valid(self):
        """Check if OTP is valid (not used and not expired)"""
        return not self.is_used and self.expires_at > timezone.now()
    
    def mark_as_used(self):
        """Mark OTP as used"""
        self.is_used = True
        self.save()

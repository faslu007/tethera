from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, EmailOTP


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Admin configuration for User model"""
    list_display = ('email', 'full_name', 'username', 'email_verified', 'phone', 'is_active', 'is_staff', 'created_at')
    list_filter = ('email_verified', 'is_active', 'is_staff', 'is_superuser', 'created_at')
    search_fields = ('email', 'full_name', 'username', 'phone')
    ordering = ('-created_at',)
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Additional Info', {'fields': ('full_name', 'phone', 'email_verified')}),
    )
    
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Additional Info', {'fields': ('full_name', 'phone', 'email_verified')}),
    )


@admin.register(EmailOTP)
class EmailOTPAdmin(admin.ModelAdmin):
    """Admin configuration for EmailOTP model"""
    list_display = ('email', 'otp', 'purpose', 'is_used', 'created_at', 'expires_at')
    list_filter = ('purpose', 'is_used', 'created_at', 'expires_at')
    search_fields = ('email', 'otp')
    readonly_fields = ('created_at', 'expires_at')
    ordering = ('-created_at',)

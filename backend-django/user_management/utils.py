import boto3
import os
from django.conf import settings
from botocore.exceptions import ClientError


class SESEmailService:
    """Service for sending emails via AWS SES"""
    
    def __init__(self):
        self.aws_access_key_id = os.getenv('AWS_ACCESS_KEY_ID')
        self.aws_secret_access_key = os.getenv('AWS_SECRET_ACCESS_KEY')
        self.aws_region = os.getenv('AWS_REGION', 'us-east-1')
        self.from_email = os.getenv('AWS_SES_FROM_EMAIL', 'noreply@tethera.com')
        
        # Initialize SES client
        self.ses_client = boto3.client(
            'ses',
            aws_access_key_id=self.aws_access_key_id,
            aws_secret_access_key=self.aws_secret_access_key,
            region_name=self.aws_region
        )
    
    def send_email(self, to_email, subject, body_html, body_text=None):
        """
        Send an email via AWS SES
        
        Args:
            to_email: Recipient email address
            subject: Email subject
            body_html: HTML body content
            body_text: Plain text body content (optional)
        
        Returns:
            dict: Response from SES API
        """
        try:
            destination = {
                'ToAddresses': [to_email]
            }
            
            message = {
                'Subject': {
                    'Data': subject,
                    'Charset': 'UTF-8'
                },
                'Body': {
                    'Html': {
                        'Data': body_html,
                        'Charset': 'UTF-8'
                    }
                }
            }
            
            if body_text:
                message['Body']['Text'] = {
                    'Data': body_text,
                    'Charset': 'UTF-8'
                }
            
            response = self.ses_client.send_email(
                Source=self.from_email,
                Destination=destination,
                Message=message
            )
            
            return {
                'success': True,
                'message_id': response['MessageId']
            }
        
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_message = e.response['Error']['Message']
            return {
                'success': False,
                'error': f"{error_code}: {error_message}"
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def send_otp_email(self, to_email, otp, purpose='email_verification'):
        """
        Send OTP email for email verification or password reset
        
        Args:
            to_email: Recipient email address
            otp: 6-digit OTP code
            purpose: 'email_verification' or 'password_reset'
        
        Returns:
            dict: Response from SES API
        """
        if purpose == 'email_verification':
            subject = 'Verify Your Email - Tethera'
            body_html = f"""
            <html>
            <head></head>
            <body>
                <h2>Email Verification</h2>
                <p>Thank you for registering with Tethera!</p>
                <p>Your verification code is: <strong style="font-size: 24px; color: #007bff;">{otp}</strong></p>
                <p>This code will expire in 10 minutes.</p>
                <p>If you didn't request this code, please ignore this email.</p>
                <br>
                <p>Best regards,<br>The Tethera Team</p>
            </body>
            </html>
            """
            body_text = f"""
            Email Verification
            
            Thank you for registering with Tethera!
            
            Your verification code is: {otp}
            
            This code will expire in 10 minutes.
            
            If you didn't request this code, please ignore this email.
            
            Best regards,
            The Tethera Team
            """
        else:  # password_reset
            subject = 'Password Reset - Tethera'
            body_html = f"""
            <html>
            <head></head>
            <body>
                <h2>Password Reset</h2>
                <p>You requested to reset your password.</p>
                <p>Your verification code is: <strong style="font-size: 24px; color: #007bff;">{otp}</strong></p>
                <p>This code will expire in 10 minutes.</p>
                <p>If you didn't request this code, please ignore this email.</p>
                <br>
                <p>Best regards,<br>The Tethera Team</p>
            </body>
            </html>
            """
            body_text = f"""
            Password Reset
            
            You requested to reset your password.
            
            Your verification code is: {otp}
            
            This code will expire in 10 minutes.
            
            If you didn't request this code, please ignore this email.
            
            Best regards,
            The Tethera Team
            """
        
        return self.send_email(to_email, subject, body_html, body_text)


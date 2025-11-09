from django.core.management.base import BaseCommand
from user_management.utils import SESEmailService


class Command(BaseCommand):
    help = 'Send a test email via AWS SES (for sandbox testing)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--email',
            type=str,
            default='faslu007@gmail.com',
            help='Email address to send test email to (default: faslu007@gmail.com)',
        )
        parser.add_argument(
            '--subject',
            type=str,
            default='Test Email from Tethera',
            help='Subject of the test email',
        )

    def handle(self, *args, **options):
        email = options['email']
        subject = options['subject']
        
        # Initialize SES service
        email_service = SESEmailService()
        
        self.stdout.write(self.style.WARNING(f'FROM: {email_service.from_email}'))
        self.stdout.write(self.style.WARNING(f'TO: {email}'))
        self.stdout.write(self.style.WARNING(f'Region: {email_service.aws_region}'))
        self.stdout.write(self.style.WARNING(''))
        self.stdout.write(self.style.WARNING(f'Sending test email to {email}...'))
        
        # Create test email content
        body_html = """
        <html>
        <head></head>
        <body>
            <h2>Test Email from Tethera</h2>
            <p>This is a test email sent from the Tethera backend using AWS SES.</p>
            <p>If you received this email, your AWS SES configuration is working correctly!</p>
            <br>
            <p><strong>Test Details:</strong></p>
            <ul>
                <li>Service: AWS SES</li>
                <li>Mode: Sandbox</li>
                <li>Purpose: Testing email functionality</li>
            </ul>
            <br>
            <p>Best regards,<br>The Tethera Team</p>
        </body>
        </html>
        """
        
        body_text = """
        Test Email from Tethera
        
        This is a test email sent from the Tethera backend using AWS SES.
        
        If you received this email, your AWS SES configuration is working correctly!
        
        Test Details:
        - Service: AWS SES
        - Mode: Sandbox
        - Purpose: Testing email functionality
        
        Best regards,
        The Tethera Team
        """
        
        # Send the email
        result = email_service.send_email(
            to_email=email,
            subject=subject,
            body_html=body_html,
            body_text=body_text
        )
        
        if result['success']:
            self.stdout.write(
                self.style.SUCCESS(
                    f'✓ Test email sent successfully to {email}!\n'
                    f'  Message ID: {result["message_id"]}'
                )
            )
        else:
            self.stdout.write(
                self.style.ERROR(
                    f'✗ Failed to send test email to {email}\n'
                    f'  Error: {result.get("error", "Unknown error")}'
                )
            )


"""
HR Notification Service
Email and SMS notifications for HR compliance events
"""

import logging
from django.core.mail import send_mail, EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings
from typing import List, Optional
import requests

logger = logging.getLogger(__name__)


class HRNotificationService:
    """
    Centralized notification service for HR compliance events
    Supports Email (SendGrid) and SMS (Africa's Talking)
    """
    
    def __init__(self):
        # Email configuration
        self.from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@urbanhive.co.ke')
        self.sendgrid_api_key = getattr(settings, 'SENDGRID_API_KEY', '')
        
        # SMS configuration (Africa's Talking)
        self.africastalking_api_key = getattr(settings, 'AFRICASTALKING_API_KEY', '')
        self.africastalking_username = getattr(settings, 'AFRICASTALKING_USERNAME', '')
        self.sms_sender_id = getattr(settings, 'SMS_SENDER_ID', 'UrbanHive')
    
    # ==================== EMAIL NOTIFICATIONS ====================
    
    def send_welcome_email(self, employee):
        """Send welcome email to new employee"""
        try:
            subject = f"Welcome to UrbanHive - {employee.first_name}!"
            
            context = {
                'employee_name': employee.get_full_name(),
                'staff_number': employee.staff_number,
                'job_title': employee.job_title,
                'date_of_joining': employee.date_of_joining,
            }
            
            html_content = render_to_string('hr/emails/welcome_employee.html', context)
            
            msg = EmailMultiAlternatives(
                subject=subject,
                body=f"Welcome {employee.first_name}! Your staff number is {employee.staff_number}",
                from_email=self.from_email,
                to=[employee.email]
            )
            msg.attach_alternative(html_content, "text/html")
            msg.send()
            
            logger.info(f"Welcome email sent to {employee.email}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send welcome email: {str(e)}")
            return False
    
    def send_leave_approval_notification(self, leave_application):
        """Notify employee of leave approval/rejection"""
        try:
            employee = leave_application.employee
            
            if leave_application.status == 'APPROVED':
                subject = "Leave Application Approved"
                message = f"Your {leave_application.get_leave_type_display()} application has been approved."
            else:
                subject = "Leave Application Update"
                message = f"Your {leave_application.get_leave_type_display()} application status: {leave_application.get_status_display()}"
            
            context = {
                'employee_name': employee.get_full_name(),
                'leave_type': leave_application.get_leave_type_display(),
                'start_date': leave_application.start_date,
                'end_date': leave_application.end_date,
                'total_days': leave_application.total_days,
                'status': leave_application.status,
                'approval_notes': leave_application.approval_notes or leave_application.rejection_reason
            }
            
            html_content = render_to_string('hr/emails/leave_status.html', context)
            
            msg = EmailMultiAlternatives(
                subject=subject,
                body=message,
                from_email=self.from_email,
                to=[employee.email]
            )
            msg.attach_alternative(html_content, "text/html")
            msg.send()
            
            logger.info(f"Leave status email sent to {employee.email}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send leave notification: {str(e)}")
            return False
    
    def send_payslip_notification(self, payslip):
        """Notify employee that payslip is ready"""
        try:
            employee = payslip.employee
            
            subject = f"Payslip Ready - {payslip.period_month}/{payslip.period_year}"
            
            context = {
                'employee_name': employee.get_full_name(),
                'period_month': payslip.period_month,
                'period_year': payslip.period_year,
                'net_pay': payslip.net_pay,
                'payslip_id': payslip.id
            }
            
            html_content = render_to_string('hr/emails/payslip_ready.html', context)
            
            msg = EmailMultiAlternatives(
                subject=subject,
                body=f"Your payslip for {payslip.period_month}/{payslip.period_year} is ready. Net Pay: KES {payslip.net_pay}",
                from_email=self.from_email,
                to=[employee.email]
            )
            msg.attach_alternative(html_content, "text/html")
            msg.send()
            
            logger.info(f"Payslip notification sent to {employee.email}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send payslip notification: {str(e)}")
            return False
    
    def send_compliance_reminder(self, recipient_email: str, compliance_item: str, due_date: str):
        """Send compliance deadline reminder"""
        try:
            subject = f"Compliance Reminder: {compliance_item}"
            message = f"Reminder: {compliance_item} is due on {due_date}"
            
            send_mail(
                subject=subject,
                message=message,
                from_email=self.from_email,
                recipient_list=[recipient_email],
                fail_silently=False
            )
            
            logger.info(f"Compliance reminder sent to {recipient_email}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send compliance reminder: {str(e)}")
            return False
    
    def send_statutory_remittance_alert(self, remittance_type: str, amount: float, due_date: str, recipients: List[str]):
        """Send alert for upcoming statutory remittance"""
        try:
            subject = f"Statutory Remittance Due: {remittance_type}"
            message = f"{remittance_type} remittance of KES {amount:,.2f} is due on {due_date}"
            
            send_mail(
                subject=subject,
                message=message,
                from_email=self.from_email,
                recipient_list=recipients,
                fail_silently=False
            )
            
            logger.info(f"Remittance alert sent to {len(recipients)} recipients")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send remittance alert: {str(e)}")
            return False
    
    def send_safety_incident_alert(self, incident, recipients: List[str]):
        """Send immediate alert for work injury incidents"""
        try:
            subject = f"URGENT: Work Injury Incident - {incident.severity}"
            message = f"Incident reported: {incident.incident_type} - Severity: {incident.severity}"
            
            send_mail(
                subject=subject,
                message=message,
                from_email=self.from_email,
                recipient_list=recipients,
                fail_silently=False
            )
            
            logger.info(f"Safety incident alert sent to {len(recipients)} recipients")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send safety incident alert: {str(e)}")
            return False
    
    # ==================== SMS NOTIFICATIONS ====================
    
    def send_sms(self, phone_number: str, message: str) -> bool:
        """
        Send SMS via Africa's Talking
        
        Args:
            phone_number: Recipient phone number (format: +254712345678)
            message: SMS message content
        """
        try:
            # Africa's Talking SMS API
            url = "https://api.africastalking.com/version1/messaging"
            
            headers = {
                'apiKey': self.africastalking_api_key,
                'Content-Type': 'application/x-www-form-urlencoded',
                'Accept': 'application/json'
            }
            
            data = {
                'username': self.africastalking_username,
                'to': phone_number,
                'message': message,
                'from': self.sms_sender_id
            }
            
            response = requests.post(url, headers=headers, data=data)
            
            if response.status_code == 201:
                logger.info(f"SMS sent successfully to {phone_number}")
                return True
            else:
                logger.error(f"SMS sending failed: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"SMS sending error: {str(e)}")
            return False
    
    def send_leave_approval_sms(self, leave_application):
        """Send SMS notification for leave approval"""
        try:
            employee = leave_application.employee
            
            if leave_application.status == 'APPROVED':
                message = f"UrbanHive: Your {leave_application.leave_type} leave from {leave_application.start_date} has been APPROVED."
            else:
                message = f"UrbanHive: Your leave application has been {leave_application.status}."
            
            return self.send_sms(employee.phone_number, message)
            
        except Exception as e:
            logger.error(f"Failed to send leave approval SMS: {str(e)}")
            return False
    
    def send_payslip_sms(self, payslip):
        """Send SMS notification when payslip is ready"""
        try:
            employee = payslip.employee
            message = f"UrbanHive: Your payslip for {payslip.period_month}/{payslip.period_year} is ready. Net Pay: KES {payslip.net_pay:,.2f}"
            
            return self.send_sms(employee.phone_number, message)
            
        except Exception as e:
            logger.error(f"Failed to send payslip SMS: {str(e)}")
            return False
    
    def send_attendance_reminder_sms(self, employee):
        """Send attendance reminder SMS"""
        try:
            message = f"UrbanHive: Reminder to clock in/out today. Your attendance is important!"
            return self.send_sms(employee.phone_number, message)
            
        except Exception as e:
            logger.error(f"Failed to send attendance reminder SMS: {str(e)}")
            return False
    
    def send_contract_expiry_sms(self, employee, days_remaining: int):
        """Send SMS notification for contract expiry"""
        try:
            message = f"UrbanHive: Your contract expires in {days_remaining} days. Please contact HR for renewal."
            return self.send_sms(employee.phone_number, message)
            
        except Exception as e:
            logger.error(f"Failed to send contract expiry SMS: {str(e)}")
            return False


# Usage Example:
"""
from core.services.hr_notifications import HRNotificationService

# Initialize service
notifier = HRNotificationService()

# Send welcome email
notifier.send_welcome_email(employee)

# Send leave approval notification
notifier.send_leave_approval_notification(leave_application)
notifier.send_leave_approval_sms(leave_application)

# Send payslip notification
notifier.send_payslip_notification(payslip)
notifier.send_payslip_sms(payslip)

# Send compliance reminder
notifier.send_compliance_reminder(
    recipient_email='finance@urbanhive.co.ke',
    compliance_item='PAYE Remittance',
    due_date='2025-01-09'
)

# Send safety incident alert
notifier.send_safety_incident_alert(
    incident=incident,
    recipients=['hse@urbanhive.co.ke', 'manager@urbanhive.co.ke']
)
"""






"""
Signals for compliance automation and notifications
"""

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone
from datetime import timedelta
from .models import (
    ComplianceObligation, ComplianceTaskExecution,
    PAYERemittance, AffordableHousingLevyRemittance,
    SocialHealthInsuranceRemittance, ComplianceCalendar,
    DirectorRegister, ShareholderRegister, BeneficialOwnershipRegister,
    CountyBusinessPermit, EstateAgentRegistration
)


@receiver(post_save, sender=ComplianceObligation)
def create_compliance_task(sender, instance, created, **kwargs):
    """
    Auto-create compliance task execution when next due date is set
    """
    if instance.next_due_date and instance.is_active:
        # Check if task already exists for this due date
        existing_task = ComplianceTaskExecution.objects.filter(
            obligation=instance,
            due_date=instance.next_due_date
        ).first()
        
        if not existing_task:
            ComplianceTaskExecution.objects.create(
                obligation=instance,
                due_date=instance.next_due_date,
                assigned_to=instance.responsible_person,
                status='PENDING'
            )


@receiver(post_save, sender=PAYERemittance)
def update_payroll_status(sender, instance, **kwargs):
    """
    Update payroll period status when all remittances are complete
    """
    payroll = instance.payroll_period
    
    # Check if all remittances are complete
    paye_done = instance.filed_on_itax and instance.payment_made
    
    try:
        ahl_done = payroll.ahl_remittance.filed_on_itax and payroll.ahl_remittance.payment_made
    except:
        ahl_done = True  # If AHL doesn't exist, consider it done
    
    try:
        shif_done = payroll.shif_remittance.filed and payroll.shif_remittance.payment_made
    except:
        shif_done = True  # If SHIF doesn't exist, consider it done
    
    if paye_done and ahl_done and shif_done:
        payroll.status = 'REMITTED'
        payroll.save()


@receiver(pre_save, sender=ComplianceTaskExecution)
def update_task_status(sender, instance, **kwargs):
    """
    Auto-update task status based on dates
    """
    if instance.completed_date and instance.status != 'COMPLETED':
        instance.status = 'COMPLETED'
    elif instance.due_date < timezone.now().date() and instance.status == 'PENDING':
        instance.status = 'OVERDUE'
    elif instance.started_date and not instance.completed_date:
        instance.status = 'IN_PROGRESS'


@receiver(post_save, sender=DirectorRegister)
def update_beneficial_ownership_on_director_change(sender, instance, created, **kwargs):
    """
    Flag beneficial ownership update when directors change
    """
    if not created and instance.status in ['RESIGNED', 'REMOVED']:
        # Create a note or task to review beneficial ownership
        pass


@receiver(post_save, sender=CountyBusinessPermit)
def create_renewal_task(sender, instance, created, **kwargs):
    """
    Auto-create renewal task when permit is close to expiry
    """
    if instance.is_active and instance.renewal_due_date:
        # Check if task exists
        obligation, _ = ComplianceObligation.objects.get_or_create(
            obligation_name=f"County Permit Renewal - {instance.county}",
            defaults={
                'obligation_description': f"Renew county business permit for {instance.business_location}",
                'regulator': 'COUNTY',
                'legal_basis': 'County Government Act',
                'frequency': 'ANNUALLY',
                'risk_level': 'HIGH',
                'evidence_required': 'Renewed permit and payment receipt',
                'next_due_date': instance.renewal_due_date,
            }
        )


@receiver(post_save, sender=EstateAgentRegistration)
def create_earb_renewal_task(sender, instance, created, **kwargs):
    """
    Auto-create EARB renewal task when certificate is close to expiry
    """
    if instance.is_current and instance.renewal_due_date:
        obligation, _ = ComplianceObligation.objects.get_or_create(
            obligation_name=f"EARB Renewal - {instance.practitioner_name}",
            defaults={
                'obligation_description': f"Renew EARB practising certificate for {instance.practitioner_name}",
                'regulator': 'EARB',
                'legal_basis': 'Estate Agents Act',
                'frequency': 'ANNUALLY',
                'risk_level': 'CRITICAL',
                'evidence_required': 'Renewed practising certificate',
                'next_due_date': instance.renewal_due_date,
            }
        )






"""
Celery tasks for core business logic workflows.
"""
import logging
from celery import shared_task
from django.utils import timezone
from django.db.models import Q
from datetime import timedelta

logger = logging.getLogger(__name__)


@shared_task(name="core.check_reservation_expiry")
def check_reservation_expiry_task():
    """
    Periodic task to check and auto-release expired reservations.
    Runs daily.
    """
    from .models import Reservation
    from .services import ReservationService
    
    try:
        count = ReservationService.check_and_release_expired()
        logger.info(f"Reservation expiry check completed. Released {count} reservations")
        return {"released_count": count}
    except Exception as e:
        logger.error(f"Error checking reservation expiry: {e}", exc_info=True)
        raise


@shared_task(name="core.send_payment_reminders")
def send_payment_reminders_task():
    """
    Periodic task to send payment reminders for upcoming due dates.
    Runs daily.
    """
    from .models import PaymentScheduleItem
    from django.core.mail import send_mail
    from django.conf import settings
    
    try:
        # Find items due in next 3 days that haven't been paid and reminders not sent
        reminder_date = timezone.now() + timedelta(days=3)
        items = PaymentScheduleItem.objects.filter(
            paid=False,
            reminder_sent=False,
            due_date__lte=reminder_date,
            due_date__gte=timezone.now()
        ).select_related("schedule__reservation__customer")
        
        count = 0
        for item in items:
            try:
                customer = item.schedule.reservation.customer
                # Send reminder email/SMS
                # This is simplified - would use proper notification service
                logger.info(f"Sending payment reminder for schedule item {item.id} to {customer.email}")
                
                item.reminder_sent = True
                item.reminder_sent_at = timezone.now()
                item.save()
                count += 1
            except Exception as e:
                logger.error(f"Error sending reminder for item {item.id}: {e}")
        
        logger.info(f"Payment reminders sent. Processed {count} items")
        return {"reminders_sent": count}
    except Exception as e:
        logger.error(f"Error sending payment reminders: {e}", exc_info=True)
        raise


@shared_task(name="core.check_payment_delinquency")
def check_payment_delinquency_task():
    """
    Periodic task to check for delinquent payments and flag them.
    Runs daily.
    """
    from .models import PaymentScheduleItem
    
    try:
        # Find items past due date that are not paid
        items = PaymentScheduleItem.objects.filter(
            paid=False,
            due_date__lt=timezone.now()
        )
        
        count = 0
        for item in items:
            if item.check_delinquency():
                count += 1
        
        logger.info(f"Delinquency check completed. Flagged {count} items")
        return {"flagged_count": count}
    except Exception as e:
        logger.error(f"Error checking payment delinquency: {e}", exc_info=True)
        raise


@shared_task(name="core.daily_reconciliation")
def daily_reconciliation_task():
    """
    Periodic task to perform daily reconciliation.
    Runs daily at end of day.
    """
    from .models import DailyReconciliation, Receipt
    from django.db.models import Sum
    from decimal import Decimal
    
    try:
        today = timezone.now().date()
        
        # Get or create today's reconciliation
        reconciliation, created = DailyReconciliation.objects.get_or_create(
            reconciliation_date=today
        )
        
        # Calculate totals by payment method
        bank_receipts = Receipt.objects.filter(
            payment_method="bank",
            posted_at__date=today,
            status="posted"
        )
        reconciliation.bank_total = bank_receipts.aggregate(Sum("amount"))["amount__sum"] or Decimal("0")
        reconciliation.bank_receipts_count = bank_receipts.count()
        
        mobile_money_receipts = Receipt.objects.filter(
            payment_method__in=["mpesa", "mobile_money"],
            posted_at__date=today,
            status="posted"
        )
        reconciliation.mobile_money_total = mobile_money_receipts.aggregate(Sum("amount"))["amount__sum"] or Decimal("0")
        reconciliation.mobile_money_receipts_count = mobile_money_receipts.count()
        
        cash_receipts = Receipt.objects.filter(
            payment_method="cash",
            posted_at__date=today,
            status="posted"
        )
        reconciliation.cash_total = cash_receipts.aggregate(Sum("amount"))["amount__sum"] or Decimal("0")
        reconciliation.cash_receipts_count = cash_receipts.count()
        
        reconciliation.save()
        
        logger.info(f"Daily reconciliation completed for {today}")
        return {
            "reconciliation_date": str(today),
            "total_collections": float(reconciliation.total_collections())
        }
    except Exception as e:
        logger.error(f"Error performing daily reconciliation: {e}", exc_info=True)
        raise


@shared_task(name="core.check_budget_overruns")
def check_budget_overruns_task():
    """
    Periodic task to check for budget overruns and send alerts.
    Runs daily.
    """
    from .models import ProjectBudget
    
    try:
        budgets = ProjectBudget.objects.filter(is_active=True)
        overrun_count = 0
        
        for budget in budgets:
            if budget.check_overrun():
                overrun_count += 1
                # Send alert (simplified - would use proper notification service)
                logger.warning(f"Budget overrun detected for project {budget.project.name}")
        
        logger.info(f"Budget overrun check completed. Found {overrun_count} overruns")
        return {"overrun_count": overrun_count}
    except Exception as e:
        logger.error(f"Error checking budget overruns: {e}", exc_info=True)
        raise


@shared_task(name="core.inherit_plot_status")
def inherit_plot_status_task():
    """
    Periodic task to ensure plots inherit status from parent Parcel/Project.
    Runs daily.
    """
    from .models import Plot
    
    try:
        plots = Plot.objects.filter(
            legal_status="pending"
        ) | Plot.objects.filter(
            planning_status="pending"
        )
        
        count = 0
        for plot in plots:
            plot.inherit_status_from_parents()
            count += 1
        
        logger.info(f"Status inheritance completed. Updated {count} plots")
        return {"updated_count": count}
    except Exception as e:
        logger.error(f"Error inheriting plot status: {e}", exc_info=True)
        raise


@shared_task(name="core.recalculate_demand_scores")
def recalculate_demand_scores_task():
    """
    Periodic task to recalculate all demand scores and update rankings.
    Runs hourly to keep rankings fresh and accurate.
    """
    from .services.demand_ranking_service import DemandRankingService
    
    try:
        logger.info("Starting demand score recalculation...")
        
        # Recalculate all scores
        DemandRankingService.recalculate_all_scores()
        
        # Update rankings
        DemandRankingService.update_rankings()
        
        logger.info("Demand score recalculation completed successfully")
        return {"status": "success", "message": "Demand scores recalculated and rankings updated"}
    except Exception as e:
        logger.error(f"Error recalculating demand scores: {e}", exc_info=True)
        raise

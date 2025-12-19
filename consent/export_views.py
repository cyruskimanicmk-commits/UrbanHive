"""
CSV Export views for consent audit reports.
"""
import csv
from datetime import datetime
from django.http import HttpResponse
from django.contrib.admin.views.decorators import staff_member_required
from django.utils import timezone
from django.db.models import Q
from .models import Consent


@staff_member_required
def export_consents_csv(request):
    """
    Export all user consents to CSV for legal compliance review.
    
    Query Parameters:
    - start_date: Filter consents from this date (YYYY-MM-DD)
    - end_date: Filter consents to this date (YYYY-MM-DD)
    - consent_type: Filter by consent type
    - status: Filter by status
    - user_id: Filter by specific user ID
    - format: 'full' for all fields, 'simple' for minimal fields (default: 'full')
    
    Returns:
    CSV file with consent records
    
    Example:
    GET /api/consent/export/?start_date=2024-01-01&end_date=2024-12-31&status=granted
    """
    # Get query parameters
    start_date = request.GET.get("start_date")
    end_date = request.GET.get("end_date")
    consent_type = request.GET.get("consent_type")
    status_filter = request.GET.get("status")
    user_id = request.GET.get("user_id")
    export_format = request.GET.get("format", "full")
    
    # Build queryset
    queryset = Consent.objects.select_related("user").all()
    
    # Apply filters
    if start_date:
        try:
            start_datetime = datetime.strptime(start_date, "%Y-%m-%d").replace(hour=0, minute=0, second=0)
            start_datetime = timezone.make_aware(start_datetime)
            queryset = queryset.filter(timestamp__gte=start_datetime)
        except ValueError:
            pass  # Invalid date format, ignore filter
    
    if end_date:
        try:
            end_datetime = datetime.strptime(end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
            end_datetime = timezone.make_aware(end_datetime)
            queryset = queryset.filter(timestamp__lte=end_datetime)
        except ValueError:
            pass  # Invalid date format, ignore filter
    
    if consent_type:
        queryset = queryset.filter(consent_type=consent_type)
    
    if status_filter:
        queryset = queryset.filter(status=status_filter)
    
    if user_id:
        try:
            queryset = queryset.filter(user_id=int(user_id))
        except (ValueError, TypeError):
            pass  # Invalid user_id, ignore filter
    
    # Order by timestamp (newest first)
    queryset = queryset.order_by("-timestamp")
    
    # Create HTTP response with CSV content type
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    
    # Generate filename with timestamp
    timestamp_str = timezone.now().strftime("%Y%m%d_%H%M%S")
    filename = f"consent_audit_report_{timestamp_str}.csv"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    
    # Create CSV writer
    writer = csv.writer(response)
    
    # Write header row based on format
    if export_format == "simple":
        # Minimal fields for quick compliance checks
        headers = [
            "User ID",
            "User Email",
            "Consent Type",
            "Status",
            "Timestamp",
            "Is Active",
        ]
    else:
        # Full fields for complete audit trail
        headers = [
            "Consent ID",
            "User ID",
            "User Email",
            "Consent Type",
            "Consent Type Display",
            "Status",
            "Status Display",
            "Timestamp",
            "Timestamp (ISO)",
            "Expires At",
            "Expires At (ISO)",
            "Is Active",
            "Is Expired",
            "IP Address",
            "User Agent",
        ]
    
    writer.writerow(headers)
    
    # Write data rows
    for consent in queryset:
        if export_format == "simple":
            row = [
                consent.user.id,
                consent.user.email,
                consent.consent_type,
                consent.status,
                consent.timestamp.strftime("%Y-%m-%d %H:%M:%S %Z"),
                "Yes" if consent.is_active else "No",
            ]
        else:
            # Full format with all fields
            row = [
                consent.id,
                consent.user.id,
                consent.user.email,
                consent.consent_type,
                consent.get_consent_type_display(),
                consent.status,
                consent.get_status_display(),
                consent.timestamp.strftime("%Y-%m-%d %H:%M:%S %Z"),
                consent.timestamp.isoformat(),
                consent.expires_at.strftime("%Y-%m-%d %H:%M:%S %Z") if consent.expires_at else "",
                consent.expires_at.isoformat() if consent.expires_at else "",
                "Yes" if consent.is_active else "No",
                "Yes" if consent.is_expired else "No",
                consent.ip_address or "",
                consent.user_agent or "",
            ]
        
        writer.writerow(row)
    
    return response


@staff_member_required
def export_consents_summary_csv(request):
    """
    Export summary of latest consent status per user per consent type.
    
    This is useful for quick compliance checks showing the current state
    of consent for each user.
    
    Query Parameters:
    - consent_type: Filter by consent type
    - status: Filter by status
    - active_only: Only include active consents (true/false, default: false)
    
    Returns:
    CSV file with summary of latest consent per user
    """
    # Get query parameters
    consent_type = request.GET.get("consent_type")
    status_filter = request.GET.get("status")
    active_only = request.GET.get("active_only", "false").lower() == "true"
    
    # Build queryset
    queryset = Consent.objects.select_related("user").all()
    
    # Apply filters
    if consent_type:
        queryset = queryset.filter(consent_type=consent_type)
    
    if status_filter:
        queryset = queryset.filter(status=status_filter)
    
    if active_only:
        # Filter to only active consents
        now = timezone.now()
        queryset = queryset.filter(
            status="granted",
            expires_at__isnull=True
        ) | queryset.filter(
            status="granted",
            expires_at__gt=now
        )
    
    # Get latest consent per user per consent type
    from django.db.models import Max
    
    latest_consents = {}
    for consent in queryset:
        key = (consent.user.id, consent.consent_type)
        if key not in latest_consents or consent.timestamp > latest_consents[key].timestamp:
            latest_consents[key] = consent
    
    # Create HTTP response with CSV content type
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    
    # Generate filename with timestamp
    timestamp_str = timezone.now().strftime("%Y%m%d_%H%M%S")
    filename = f"consent_summary_report_{timestamp_str}.csv"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    
    # Create CSV writer
    writer = csv.writer(response)
    
    # Write header row
    headers = [
        "User ID",
        "User Email",
        "Consent Type",
        "Consent Type Display",
        "Latest Status",
        "Latest Status Display",
        "Latest Timestamp",
        "Is Active",
        "Expires At",
    ]
    writer.writerow(headers)
    
    # Write data rows
    for (user_id, consent_type_key), consent in sorted(latest_consents.items()):
        row = [
            consent.user.id,
            consent.user.email,
            consent.consent_type,
            consent.get_consent_type_display(),
            consent.status,
            consent.get_status_display(),
            consent.timestamp.strftime("%Y-%m-%d %H:%M:%S %Z"),
            "Yes" if consent.is_active else "No",
            consent.expires_at.strftime("%Y-%m-%d %H:%M:%S %Z") if consent.expires_at else "",
        ]
        writer.writerow(row)
    
    return response


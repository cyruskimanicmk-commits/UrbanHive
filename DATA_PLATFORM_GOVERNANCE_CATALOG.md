# Data Platform Governance and Catalog
## RBAC, Purpose-Based Access, Quality Gates, and Data Catalog

---

## Overview

This document defines the governance framework for the Analytics and ML Data Platform, including RBAC enforcement, purpose-based access control, data catalog, quality gates, and consent management.

---

## 1. Data Catalog

### Catalog Structure

**Components:**
- Dataset metadata (owner, retention, lineage)
- Quality check definitions
- Consent rules
- Access policies

**Implementation:**

```python
# Data Platform: models/data_catalog.py
from django.db import models
import uuid

class DataCatalog(models.Model):
    """
    Data catalog for all datasets
    """
    dataset_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    dataset_name = models.CharField(max_length=200, unique=True)
    dataset_type = models.CharField(
        max_length=50,
        choices=[
            ('raw', 'Raw Zone'),
            ('curated', 'Curated Zone'),
            ('feature', 'Feature Zone')
        ]
    )
    table_name = models.CharField(max_length=200)
    owner_department = models.CharField(max_length=50)
    description = models.TextField()
    
    # Retention
    retention_days = models.IntegerField()
    retention_policy = models.CharField(
        max_length=50,
        choices=[
            ('delete', 'Delete after retention'),
            ('archive', 'Archive after retention'),
            ('anonymize', 'Anonymize after retention')
        ]
    )
    
    # Consent
    consent_required = models.BooleanField(default=False)
    consent_type = models.CharField(
        max_length=50,
        choices=[
            ('marketing', 'Marketing Consent'),
            ('data_processing', 'Data Processing Consent'),
            ('third_party', 'Third Party Consent')
        ],
        null=True,
        blank=True
    )
    
    # Quality checks
    quality_checks = models.JSONField(default=list)  # List of quality check rules
    
    # Lineage
    lineage = models.JSONField(default=dict)  # Source → transformations → consumers
    
    # Access policies
    access_policies = models.JSONField(default=list)  # RBAC and purpose-based policies
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'data_catalog'
        indexes = [
            models.Index(fields=['dataset_name']),
            models.Index(fields=['dataset_type']),
            models.Index(fields=['owner_department']),
        ]
    
    def __str__(self):
        return self.dataset_name

# Example catalog entries
CATALOG_ENTRIES = [
    {
        'dataset_name': 'curated_leads',
        'dataset_type': 'curated',
        'table_name': 'curated_leads',
        'owner_department': 'marketing',
        'description': 'Validated lead data with funnel stages',
        'retention_days': 1095,  # 3 years
        'retention_policy': 'anonymize',
        'consent_required': True,
        'consent_type': 'marketing',
        'quality_checks': [
            {'name': 'canonical_id_presence', 'enabled': True},
            {'name': 'funnel_stage_valid', 'enabled': True}
        ],
        'lineage': {
            'source': 'raw_rems_events',
            'transformations': ['schema_validation', 'funnel_stage_assignment'],
            'consumers': ['features_lead_quality_scores', 'ml_workspace']
        }
    },
    {
        'dataset_name': 'curated_journals',
        'dataset_type': 'curated',
        'table_name': 'curated_journals',
        'owner_department': 'finance',
        'description': 'Validated journal entries with balance checks',
        'retention_days': 2555,  # 7 years
        'retention_policy': 'archive',
        'consent_required': False,
        'quality_checks': [
            {'name': 'double_entry_balance', 'enabled': True},
            {'name': 'subledger_gl_reconciliation', 'enabled': True}
        ],
        'lineage': {
            'source': 'raw_afms_events',
            'transformations': ['balance_validation', 'reconciliation_check'],
            'consumers': ['features_cash_collection_risk', 'power_bi']
        }
    }
]
```

---

## 2. Quality Gates

### Quality Check Definitions

**Types:**
1. **Double-Entry Balance**: Journals must balance
2. **Subledger to GL Reconciliation**: Receivables must match GL
3. **Milestone Integrity**: Cleared milestones must have receipts
4. **Data Completeness**: Critical fields must not be NULL
5. **Anomaly Detection**: Suspicious spikes in refunds, reversals

**Implementation:**

```python
# Data Platform: services/quality_gate_service.py
from django.db import connection
from data_platform.models import DataQualityLog, DataCatalog
import logging

logger = logging.getLogger(__name__)

class QualityGateService:
    """
    Quality gate service for data validation
    """
    
    @staticmethod
    def run_quality_checks(dataset_name):
        """Run all quality checks for a dataset"""
        catalog_entry = DataCatalog.objects.get(dataset_name=dataset_name)
        quality_checks = catalog_entry.quality_checks
        
        results = []
        all_passed = True
        
        for check_config in quality_checks:
            if not check_config.get('enabled', True):
                continue
            
            check_name = check_config['name']
            check_func = QualityGateService._get_check_function(check_name)
            
            if check_func:
                result = check_func(dataset_name)
                results.append(result)
                
                if not result['passed']:
                    all_passed = False
                    
                    # Log failure
                    DataQualityLog.objects.create(
                        dataset_name=dataset_name,
                        check_name=check_name,
                        status='failed',
                        error_message=result.get('error'),
                        expected_value=result.get('expected'),
                        actual_value=result.get('actual')
                    )
        
        return {
            'all_passed': all_passed,
            'results': results
        }
    
    @staticmethod
    def _get_check_function(check_name):
        """Get quality check function by name"""
        checks = {
            'double_entry_balance': QualityGateService._check_double_entry_balance,
            'subledger_gl_reconciliation': QualityGateService._check_subledger_gl_reconciliation,
            'milestone_integrity': QualityGateService._check_milestone_integrity,
            'data_completeness': QualityGateService._check_data_completeness,
            'anomaly_detection': QualityGateService._check_anomalies
        }
        return checks.get(check_name)
    
    @staticmethod
    def _check_double_entry_balance(dataset_name):
        """Check double-entry balance for journals"""
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT journal_id, 
                       SUM(debit_amount_kes) as debits,
                       SUM(credit_amount_kes) as credits
                FROM curated_journals
                WHERE status = 'posted'
                GROUP BY journal_id
                HAVING ABS(SUM(debit_amount_kes) - SUM(credit_amount_kes)) > 0.01
            """)
            
            unbalanced = cursor.fetchall()
            
            if unbalanced:
                return {
                    'passed': False,
                    'error': f"Found {len(unbalanced)} unbalanced journals",
                    'expected': 'debits = credits',
                    'actual': f"{len(unbalanced)} journals unbalanced"
                }
            
            return {'passed': True}
    
    @staticmethod
    def _check_subledger_gl_reconciliation(dataset_name):
        """Check subledger to GL reconciliation"""
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT 
                  (SELECT SUM(receivable_amount_kes) 
                   FROM curated_receivables 
                   WHERE status = 'outstanding') as subledger,
                  (SELECT SUM(debit_amount_kes) - SUM(credit_amount_kes) 
                   FROM curated_journals 
                   WHERE account_to_code = '1200' AND status = 'posted') as gl_total
            """)
            
            result = cursor.fetchone()
            subledger_total = result[0] or 0
            gl_total = result[1] or 0
            variance = abs(subledger_total - gl_total)
            
            if variance > 0.01:  # Allow 1 cent variance
                return {
                    'passed': False,
                    'error': f"Subledger ({subledger_total}) does not match GL ({gl_total})",
                    'expected': gl_total,
                    'actual': subledger_total,
                    'variance': variance
                }
            
            return {'passed': True}
    
    @staticmethod
    def _check_milestone_integrity(dataset_name):
        """Check milestone integrity"""
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT milestone_id, receipt_id
                FROM curated_cleared_milestones
                WHERE receipt_id IS NOT NULL
                  AND receipt_id NOT IN (SELECT receipt_id FROM curated_receipts)
            """)
            
            orphaned = cursor.fetchall()
            
            if orphaned:
                return {
                    'passed': False,
                    'error': f"Found {len(orphaned)} orphaned milestones",
                    'expected': 'All milestones have receipts',
                    'actual': f"{len(orphaned)} orphaned"
                }
            
            return {'passed': True}
    
    @staticmethod
    def _check_data_completeness(dataset_name):
        """Check data completeness"""
        # Implementation depends on dataset
        # Check for NULL critical fields
        return {'passed': True}
    
    @staticmethod
    def _check_anomalies(dataset_name):
        """Check for anomalies (spikes in refunds, reversals)"""
        with connection.cursor() as cursor:
            # Check for suspicious spike in refunds (3x average)
            cursor.execute("""
                WITH daily_refunds AS (
                    SELECT DATE(created_at) as date, COUNT(*) as refund_count
                    FROM curated_refunds
                    WHERE created_at >= NOW() - INTERVAL '30 days'
                    GROUP BY DATE(created_at)
                ),
                avg_refunds AS (
                    SELECT AVG(refund_count) as avg_count
                    FROM daily_refunds
                )
                SELECT date, refund_count
                FROM daily_refunds, avg_refunds
                WHERE refund_count > avg_count * 3
            """)
            
            anomalies = cursor.fetchall()
            
            if anomalies:
                return {
                    'passed': False,
                    'error': f"Found {len(anomalies)} days with suspicious refund spikes",
                    'expected': 'Normal refund pattern',
                    'actual': f"{len(anomalies)} anomaly days"
                }
            
            return {'passed': True}
    
    @staticmethod
    def block_downstream_use(dataset_name, reason):
        """Block downstream use of dataset"""
        catalog_entry = DataCatalog.objects.get(dataset_name=dataset_name)
        catalog_entry.access_policies.append({
            'action': 'block',
            'reason': reason,
            'blocked_at': datetime.now().isoformat()
        })
        catalog_entry.save()
        
        # Notify dataset owner and Admin 1/2
        notify_dataset_blocked(dataset_name, reason)
```

---

## 3. RBAC and Purpose-Based Access

### Access Control Model

**Layers:**
1. **RBAC**: Role-based access (county, project, department)
2. **Purpose-Based**: Purpose of data use (analytics, ML, reporting)
3. **Field-Level**: Sensitive fields masked/aggregated

**Implementation:**

```python
# Data Platform: services/access_control_service.py
from data_platform.models import BridgeSecurity, DataCatalog
from django.contrib.auth.models import User

class AccessControlService:
    """
    Access control service for data platform
    """
    
    @staticmethod
    def check_access(user, dataset_name, purpose='analytics'):
        """Check if user has access to dataset for given purpose"""
        # Get user's RBAC scopes
        user_scopes = BridgeSecurity.objects.filter(
            user_email=user.email,
            is_active=True
        )
        
        # Get dataset catalog entry
        catalog_entry = DataCatalog.objects.get(dataset_name=dataset_name)
        
        # Check RBAC scope
        if not AccessControlService._check_rbac_scope(user_scopes, catalog_entry):
            return {'allowed': False, 'reason': 'RBAC scope mismatch'}
        
        # Check purpose-based access
        if not AccessControlService._check_purpose_access(user, catalog_entry, purpose):
            return {'allowed': False, 'reason': 'Purpose not allowed'}
        
        # Check consent (if required)
        if catalog_entry.consent_required:
            if not AccessControlService._check_consent(user, catalog_entry):
                return {'allowed': False, 'reason': 'Consent not granted'}
        
        return {'allowed': True}
    
    @staticmethod
    def _check_rbac_scope(user_scopes, catalog_entry):
        """Check if user's RBAC scope allows access"""
        # If user is admin, allow all
        if user_scopes.filter(is_admin=True).exists():
            return True
        
        # Check department scope
        user_departments = user_scopes.values_list('department_code', flat=True)
        if catalog_entry.owner_department in user_departments:
            return True
        
        # Check county/project scope (if applicable)
        # Implementation depends on dataset
        
        return False
    
    @staticmethod
    def _check_purpose_access(user, catalog_entry, purpose):
        """Check purpose-based access"""
        access_policies = catalog_entry.access_policies
        
        for policy in access_policies:
            if policy.get('purpose') == purpose:
                allowed_roles = policy.get('allowed_roles', [])
                user_roles = user_scopes.values_list('role', flat=True)
                
                if any(role in allowed_roles for role in user_roles):
                    return True
        
        return False
    
    @staticmethod
    def _check_consent(user, catalog_entry):
        """Check if user has required consent"""
        # Check consent flags in user profile
        # Implementation depends on consent system
        return True
    
    @staticmethod
    def apply_field_masking(user, dataset_name, data):
        """Apply field masking based on user's access level"""
        catalog_entry = DataCatalog.objects.get(dataset_name=dataset_name)
        user_scopes = BridgeSecurity.objects.filter(
            user_email=user.email,
            is_active=True
        )
        
        # Check if user is finance/HR (full access)
        is_finance = user_scopes.filter(department_code='finance').exists()
        is_hr = user_scopes.filter(department_code='hr').exists()
        is_admin = user_scopes.filter(is_admin=True).exists()
        
        if is_finance or is_hr or is_admin:
            return data  # No masking
        
        # Apply masking rules
        masked_data = data.copy()
        
        # Mask sensitive finance fields
        if 'gross_salary_kes' in masked_data:
            masked_data['gross_salary_kes'] = None  # Masked
        
        if 'tax_withheld_kes' in masked_data:
            masked_data['tax_withheld_kes'] = None  # Masked
        
        # Aggregate instead of showing line items
        if 'receivable_amount_kes' in masked_data and 'invoice_id' in masked_data:
            # Show aggregated total only
            masked_data.pop('invoice_id')
        
        return masked_data
```

---

## 4. Data Quality Log

### Quality Log Schema

```python
# Data Platform: models/data_quality_log.py
from django.db import models
import uuid

class DataQualityLog(models.Model):
    """
    Log of data quality checks
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    dataset_name = models.CharField(max_length=200)
    check_name = models.CharField(max_length=100)
    status = models.CharField(
        max_length=50,
        choices=[
            ('passed', 'Passed'),
            ('failed', 'Failed'),
            ('warning', 'Warning')
        ]
    )
    error_message = models.TextField(null=True, blank=True)
    expected_value = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)
    actual_value = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)
    variance = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)
    checked_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'data_quality_log'
        indexes = [
            models.Index(fields=['dataset_name', 'checked_at']),
            models.Index(fields=['status', 'checked_at']),
        ]
```

---

**Document Version**: 1.0.0  
**Last Updated**: 2024-01-15  
**Owner**: Data Platform Team








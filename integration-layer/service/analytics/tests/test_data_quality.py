"""
Automated Data Quality Tests for Analytics Store
Validates data integrity before Power BI refresh
"""
import pytest
from django.test import TestCase
from django.db import connection
from decimal import Decimal
from datetime import date, timedelta
from analytics.models import (
    FactJournals, FactReceivables, FactClearedMilestones,
    FactReceipts, AnalyticsQualityLog
)


class DataQualityTests(TestCase):
    """Data quality validation tests"""

    def setUp(self):
        """Set up test data"""
        self.today = date.today()
        self.yesterday = self.today - timedelta(days=1)

    def test_double_entry_balance(self):
        """
        Test: All journals must balance (debits = credits)
        """
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT 
                    journal_id,
                    SUM(debit_amount_kes) as total_debits,
                    SUM(credit_amount_kes) as total_credits,
                    ABS(SUM(debit_amount_kes) - SUM(credit_amount_kes)) as variance
                FROM fact_journals
                WHERE status = 'posted'
                GROUP BY journal_id
                HAVING ABS(SUM(debit_amount_kes) - SUM(credit_amount_kes)) > 0.01
            """)
            
            unbalanced_journals = cursor.fetchall()
            
            if unbalanced_journals:
                # Log failure
                for journal_id, total_debits, total_credits, variance in unbalanced_journals:
                    AnalyticsQualityLog.objects.create(
                        check_name="double_entry_balance",
                        check_type="double_entry",
                        status="failed",
                        expected_value=total_credits,
                        actual_value=total_debits,
                        variance=variance,
                        error_message=f"Journal {journal_id} is unbalanced: debits={total_debits}, credits={total_credits}"
                    )
                
                pytest.fail(f"Found {len(unbalanced_journals)} unbalanced journals")
            
            # Log success
            AnalyticsQualityLog.objects.create(
                check_name="double_entry_balance",
                check_type="double_entry",
                status="passed",
                expected_value=0,
                actual_value=0,
                variance=0
            )

    def test_subledger_gl_reconciliation(self):
        """
        Test: Receivables subledger must match GL receivables account
        """
        with connection.cursor() as cursor:
            # Get subledger total
            cursor.execute("""
                SELECT SUM(receivable_amount_kes) as subledger_total
                FROM fact_receivables
                WHERE status = 'outstanding'
            """)
            subledger_result = cursor.fetchone()
            subledger_total = subledger_result[0] if subledger_result[0] else Decimal('0')
            
            # Get GL total (receivables account = 1200)
            cursor.execute("""
                SELECT 
                    SUM(debit_amount_kes) - SUM(credit_amount_kes) as gl_total
                FROM fact_journals
                WHERE account_to_code = '1200' AND status = 'posted'
            """)
            gl_result = cursor.fetchone()
            gl_total = gl_result[0] if gl_result[0] else Decimal('0')
            
            variance = abs(subledger_total - gl_total)
            tolerance = Decimal('0.01')  # Allow 1 cent variance
            
            if variance > tolerance:
                # Log failure
                AnalyticsQualityLog.objects.create(
                    check_name="subledger_gl_reconciliation",
                    check_type="subledger_gl",
                    status="failed",
                    expected_value=gl_total,
                    actual_value=subledger_total,
                    variance=variance,
                    error_message=f"Subledger ({subledger_total}) does not match GL ({gl_total}), variance: {variance}"
                )
                
                pytest.fail(f"Subledger to GL reconciliation failed: variance={variance}")
            
            # Log success
            AnalyticsQualityLog.objects.create(
                check_name="subledger_gl_reconciliation",
                check_type="subledger_gl",
                status="passed",
                expected_value=gl_total,
                actual_value=subledger_total,
                variance=variance
            )

    def test_milestone_integrity(self):
        """
        Test: Cleared milestones must have corresponding receipts
        """
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT milestone_id, receipt_id
                FROM fact_cleared_milestones
                WHERE receipt_id IS NOT NULL
                  AND receipt_id NOT IN (SELECT receipt_id FROM fact_receipts)
            """)
            
            orphaned_milestones = cursor.fetchall()
            
            if orphaned_milestones:
                # Log failure
                for milestone_id, receipt_id in orphaned_milestones:
                    AnalyticsQualityLog.objects.create(
                        check_name="milestone_integrity",
                        check_type="milestone_integrity",
                        status="failed",
                        expected_value=receipt_id,
                        actual_value=None,
                        variance=None,
                        error_message=f"Milestone {milestone_id} references non-existent receipt {receipt_id}"
                    )
                
                pytest.fail(f"Found {len(orphaned_milestones)} orphaned milestones")
            
            # Log success
            AnalyticsQualityLog.objects.create(
                check_name="milestone_integrity",
                check_type="milestone_integrity",
                status="passed",
                expected_value=0,
                actual_value=0,
                variance=0
            )

    def test_receipt_reconciliation_integrity(self):
        """
        Test: Reconciled receipts must have cleared milestones
        """
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT receipt_id
                FROM fact_receipts
                WHERE reconciled = TRUE
                  AND receipt_id NOT IN (
                      SELECT receipt_id 
                      FROM fact_cleared_milestones 
                      WHERE receipt_id IS NOT NULL
                  )
            """)
            
            unreconciled_receipts = cursor.fetchall()
            
            if unreconciled_receipts:
                # Log failure
                for (receipt_id,) in unreconciled_receipts:
                    AnalyticsQualityLog.objects.create(
                        check_name="receipt_reconciliation_integrity",
                        check_type="milestone_integrity",
                        status="failed",
                        expected_value=receipt_id,
                        actual_value=None,
                        variance=None,
                        error_message=f"Receipt {receipt_id} is marked reconciled but has no cleared milestone"
                    )
                
                pytest.fail(f"Found {len(unreconciled_receipts)} receipts marked reconciled without milestones")
            
            # Log success
            AnalyticsQualityLog.objects.create(
                check_name="receipt_reconciliation_integrity",
                check_type="milestone_integrity",
                status="passed",
                expected_value=0,
                actual_value=0,
                variance=0
            )

    def test_deal_receivable_consistency(self):
        """
        Test: Deal receivables must match deal total price
        """
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT 
                    d.deal_id,
                    d.total_price_kes,
                    COALESCE(SUM(r.receivable_amount_kes), 0) as total_receivables
                FROM fact_deals d
                LEFT JOIN fact_receivables r ON r.deal_key = d.deal_key
                WHERE d.status = 'active'
                GROUP BY d.deal_id, d.total_price_kes
                HAVING ABS(d.total_price_kes - COALESCE(SUM(r.receivable_amount_kes), 0)) > 0.01
            """)
            
            inconsistent_deals = cursor.fetchall()
            
            if inconsistent_deals:
                # Log failure
                for deal_id, total_price, total_receivables in inconsistent_deals:
                    variance = abs(total_price - total_receivables)
                    AnalyticsQualityLog.objects.create(
                        check_name="deal_receivable_consistency",
                        check_type="data_consistency",
                        status="failed",
                        expected_value=total_price,
                        actual_value=total_receivables,
                        variance=variance,
                        error_message=f"Deal {deal_id} receivables ({total_receivables}) do not match deal price ({total_price})"
                    )
                
                pytest.fail(f"Found {len(inconsistent_deals)} deals with inconsistent receivables")
            
            # Log success
            AnalyticsQualityLog.objects.create(
                check_name="deal_receivable_consistency",
                check_type="data_consistency",
                status="passed",
                expected_value=0,
                actual_value=0,
                variance=0
            )

    def test_commission_accuracy(self):
        """
        Test: Commission amounts must match deal amount * commission rate
        """
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT 
                    c.commission_id,
                    c.deal_amount_kes,
                    c.commission_rate,
                    c.commission_amount_kes,
                    (c.deal_amount_kes * c.commission_rate / 100) as expected_commission
                FROM fact_commissions c
                WHERE ABS(c.commission_amount_kes - (c.deal_amount_kes * c.commission_rate / 100)) > 0.01
            """)
            
            inaccurate_commissions = cursor.fetchall()
            
            if inaccurate_commissions:
                # Log failure
                for commission_id, deal_amount, rate, actual, expected in inaccurate_commissions:
                    variance = abs(actual - expected)
                    AnalyticsQualityLog.objects.create(
                        check_name="commission_accuracy",
                        check_type="data_consistency",
                        status="failed",
                        expected_value=expected,
                        actual_value=actual,
                        variance=variance,
                        error_message=f"Commission {commission_id} amount ({actual}) does not match calculated ({expected})"
                    )
                
                pytest.fail(f"Found {len(inaccurate_commissions)} inaccurate commissions")
            
            # Log success
            AnalyticsQualityLog.objects.create(
                check_name="commission_accuracy",
                check_type="data_consistency",
                status="passed",
                expected_value=0,
                actual_value=0,
                variance=0
            )

    def test_data_completeness(self):
        """
        Test: Critical fields must not be NULL
        """
        with connection.cursor() as cursor:
            # Check fact_deals
            cursor.execute("""
                SELECT COUNT(*) 
                FROM fact_deals
                WHERE deal_id IS NULL 
                   OR customer_key IS NULL 
                   OR listing_key IS NULL
                   OR total_price_kes IS NULL
            """)
            incomplete_deals = cursor.fetchone()[0]
            
            # Check fact_receivables
            cursor.execute("""
                SELECT COUNT(*) 
                FROM fact_receivables
                WHERE receivable_id IS NULL 
                   OR deal_key IS NULL 
                   OR customer_key IS NULL
                   OR receivable_amount_kes IS NULL
            """)
            incomplete_receivables = cursor.fetchone()[0]
            
            # Check fact_journals
            cursor.execute("""
                SELECT COUNT(*) 
                FROM fact_journals
                WHERE journal_id IS NULL 
                   OR posting_date IS NULL 
                   OR debit_amount_kes IS NULL
                   OR credit_amount_kes IS NULL
            """)
            incomplete_journals = cursor.fetchone()[0]
            
            total_incomplete = incomplete_deals + incomplete_receivables + incomplete_journals
            
            if total_incomplete > 0:
                # Log failure
                AnalyticsQualityLog.objects.create(
                    check_name="data_completeness",
                    check_type="data_completeness",
                    status="failed",
                    expected_value=0,
                    actual_value=total_incomplete,
                    variance=total_incomplete,
                    error_message=f"Found {total_incomplete} rows with NULL critical fields: deals={incomplete_deals}, receivables={incomplete_receivables}, journals={incomplete_journals}"
                )
                
                pytest.fail(f"Found {total_incomplete} incomplete rows")
            
            # Log success
            AnalyticsQualityLog.objects.create(
                check_name="data_completeness",
                check_type="data_completeness",
                status="passed",
                expected_value=0,
                actual_value=0,
                variance=0
            )

    def test_date_consistency(self):
        """
        Test: Date keys must match actual dates
        """
        with connection.cursor() as cursor:
            # Check fact_deals
            cursor.execute("""
                SELECT COUNT(*) 
                FROM fact_deals d
                JOIN dim_date dd ON d.date_key = dd.date_key
                WHERE DATE(d.created_at) != dd.date
            """)
            inconsistent_dates = cursor.fetchone()[0]
            
            if inconsistent_dates > 0:
                # Log failure
                AnalyticsQualityLog.objects.create(
                    check_name="date_consistency",
                    check_type="data_consistency",
                    status="failed",
                    expected_value=0,
                    actual_value=inconsistent_dates,
                    variance=inconsistent_dates,
                    error_message=f"Found {inconsistent_dates} rows with inconsistent date keys"
                )
                
                pytest.fail(f"Found {inconsistent_dates} rows with inconsistent dates")
            
            # Log success
            AnalyticsQualityLog.objects.create(
                check_name="date_consistency",
                check_type="data_consistency",
                status="passed",
                expected_value=0,
                actual_value=0,
                variance=0
            )

    def run_all_quality_checks(self):
        """
        Run all quality checks and return results
        """
        results = {
            "double_entry_balance": None,
            "subledger_gl_reconciliation": None,
            "milestone_integrity": None,
            "receipt_reconciliation_integrity": None,
            "deal_receivable_consistency": None,
            "commission_accuracy": None,
            "data_completeness": None,
            "date_consistency": None
        }
        
        checks = [
            ("double_entry_balance", self.test_double_entry_balance),
            ("subledger_gl_reconciliation", self.test_subledger_gl_reconciliation),
            ("milestone_integrity", self.test_milestone_integrity),
            ("receipt_reconciliation_integrity", self.test_receipt_reconciliation_integrity),
            ("deal_receivable_consistency", self.test_deal_receivable_consistency),
            ("commission_accuracy", self.test_commission_accuracy),
            ("data_completeness", self.test_data_completeness),
            ("date_consistency", self.test_date_consistency),
        ]
        
        for check_name, check_func in checks:
            try:
                check_func()
                results[check_name] = "passed"
            except AssertionError as e:
                results[check_name] = f"failed: {str(e)}"
            except Exception as e:
                results[check_name] = f"error: {str(e)}"
        
        return results

    def get_quality_score(self):
        """
        Calculate overall data quality score
        """
        results = self.run_all_quality_checks()
        passed = sum(1 for r in results.values() if r == "passed")
        total = len(results)
        
        return (passed / total) * 100 if total > 0 else 0








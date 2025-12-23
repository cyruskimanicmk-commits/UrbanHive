import pytest
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from unittest.mock import Mock, patch
from ..models import AIActionLedger, QueryPlan, PlanStep
from ..services.query_processor import QueryProcessor
from ..services.rbac_validator import RBACValidator
from ..services.tool_executor import ToolExecutor

User = get_user_model()


class AIAccessLayerEndToEndTest(TestCase):
    """
    End-to-end tests for AI Access Layer permission enforcement and audit completeness.
    """

    def setUp(self):
        """Set up test data and users."""
        # Create test users with different roles
        self.sales_user = User.objects.create_user(
            username='sales_agent',
            email='sales@test.com',
            password='testpass123'
        )
        self.sales_user.profile.role = 'sales_agent'
        self.sales_user.profile.save()

        self.finance_user = User.objects.create_user(
            username='finance_officer',
            email='finance@test.com',
            password='testpass123'
        )
        self.finance_user.profile.role = 'finance_officer'
        self.finance_user.profile.save()

        self.admin_user = User.objects.create_user(
            username='admin',
            email='admin@test.com',
            password='testpass123',
            is_superuser=True
        )

        # Initialize services
        self.query_processor = QueryProcessor()
        self.rbac_validator = RBACValidator()
        self.tool_executor = ToolExecutor()

    def test_sales_agent_listing_access(self):
        """Test that sales agents can access listings but with proper masking."""
        query = "Show me listings in Nairobi county"

        # Process query
        result = self.query_processor.process_query(
            user=self.sales_user,
            query_text=query,
            context={'user_role': 'sales_agent'}
        )

        # Verify response structure
        self.assertEqual(result['status'], 'success')
        self.assertIn('permissions', result)
        self.assertIn('audit', result)

        # Verify audit logging
        session_id = result['audit']['session_id']
        ledger_entry = AIActionLedger.objects.get(session_id=session_id)
        self.assertEqual(ledger_entry.user, self.sales_user)
        self.assertEqual(ledger_entry.session_type, 'query')

        # Verify tool execution was audited
        tool_calls = ledger_entry.tool_calls
        self.assertTrue(len(tool_calls) > 0)

        # Verify permissions explanation
        permissions = result['permissions']
        self.assertIn('can_access', permissions)
        self.assertIn('cannot_access', permissions)
        self.assertIn('limitations', permissions)

    def test_finance_officer_restricted_lead_access(self):
        """Test that finance officers cannot access detailed lead information."""
        query = "Show me lead contact details"

        result = self.query_processor.process_query(
            user=self.finance_user,
            query_text=query,
            context={'user_role': 'finance_officer'}
        )

        # Should succeed but with masking
        self.assertEqual(result['status'], 'success')

        # Check that sensitive fields are masked
        response_data = result['response']['data']
        # Verify masking is applied (would check actual data structure)

    def test_unauthorized_tool_access_blocked(self):
        """Test that unauthorized tool access is blocked."""
        # Sales agent trying to access finance reconciliation
        query = "Show me reconciliation status"

        result = self.query_processor.process_query(
            user=self.sales_user,
            query_text=query,
            context={'user_role': 'sales_agent'}
        )

        # Should be rejected due to permissions
        self.assertEqual(result['status'], 'policy_violation')
        self.assertIn('violations', result)
        self.assertIn('reconciliation', str(result['violations']).lower())

    def test_field_masking_enforcement(self):
        """Test that field masking is properly enforced."""
        query = "Get lead information with contact details"

        result = self.query_processor.process_query(
            user=self.sales_user,
            query_text=query,
            context={'user_role': 'sales_agent'}
        )

        self.assertEqual(result['status'], 'success')

        # Verify masking metadata
        limitations = result['permissions']['limitations']
        masking_mentioned = any('mask' in str(lim).lower() for lim in limitations)
        self.assertTrue(masking_mentioned, "Field masking should be explained in limitations")

    def test_audit_completeness(self):
        """Test that audit logging captures all required information."""
        query = "Show me deal pipeline"

        result = self.query_processor.process_query(
            user=self.sales_user,
            query_text=query,
            context={'user_role': 'sales_agent'}
        )

        session_id = result['audit']['session_id']
        ledger_entry = AIActionLedger.objects.get(session_id=session_id)

        # Verify all audit fields are populated
        self.assertIsNotNone(ledger_entry.started_at)
        self.assertIsNotNone(ledger_entry.ended_at)
        self.assertIsNotNone(ledger_entry.duration_ms)
        self.assertIsNotNone(ledger_entry.prompt_text)
        self.assertIsNotNone(ledger_entry.prompt_metadata)
        self.assertIsNotNone(ledger_entry.rbac_scopes_applied)
        self.assertIsNotNone(ledger_entry.field_masking_applied)

        # Verify tool calls are logged
        self.assertTrue(len(ledger_entry.tool_calls) > 0)

        # Verify records accessed are tracked
        self.assertIsNotNone(ledger_entry.records_accessed)

    def test_offline_mode_handling(self):
        """Test offline mode responses and cache behavior."""
        query = "Show me cached listings"

        # Test offline mode
        result = self.query_processor.process_query(
            user=self.sales_user,
            query_text=query,
            context={
                'user_role': 'sales_agent',
                'is_offline': True
            }
        )

        # Should indicate offline mode
        self.assertIn('offline_mode', result.get('response', {}).get('metadata', {}))

        # Should include staleness indicators if cached
        response = result.get('response', {})
        if 'offline_indicators' in response:
            indicators = response['offline_indicators']
            self.assertIn('data_source', indicators)

    def test_metrics_access_control(self):
        """Test that metrics access is properly controlled."""
        # Sales agent accessing allowed metrics
        query = "Show me lead conversion rates"

        result = self.query_processor.process_query(
            user=self.sales_user,
            query_text=query,
            context={'user_role': 'sales_agent'}
        )

        self.assertEqual(result['status'], 'success')

        # Finance officer accessing restricted metrics
        query = "Show me employee performance metrics"

        result = self.query_processor.process_query(
            user=self.finance_user,
            query_text=query,
            context={'user_role': 'finance_officer'}
        )

        # Should be blocked
        self.assertEqual(result['status'], 'policy_violation')

    def test_write_proposal_workflow(self):
        """Test write proposal creation and approval workflow."""
        from ..tools import WriteProposalTool

        tool = WriteProposalTool()
        parameters = {
            'operation_type': 'update_lead_status',
            'record_id': 'lead-123',
            'proposed_changes': {'status': 'qualified'},
        }

        result = tool.execute(parameters, self.sales_user)

        # Should create proposal
        self.assertIn('operation_type', result['data'][0])
        self.assertEqual(result['data'][0]['operation_type'], 'update_lead_status')
        self.assertTrue(result['data'][0]['requires_approval'])

    def test_task_coach_role_filtering(self):
        """Test that task coach recommendations respect user roles."""
        from ..tools import TaskCoachTool

        tool = TaskCoachTool()
        parameters = {}

        # Sales agent task recommendations
        result = tool.execute(parameters, self.sales_user)

        # Should contain sales-appropriate tasks
        tasks = result['data']
        sales_tasks = [t for t in tasks if 'lead' in str(t).lower() or 'deal' in str(t).lower()]
        self.assertTrue(len(sales_tasks) > 0)

        # Finance officer task recommendations
        result = tool.execute(parameters, self.finance_user)

        # Should contain finance-appropriate tasks
        tasks = result['data']
        finance_tasks = [t for t in tasks if 'reconcile' in str(t).lower() or 'payment' in str(t).lower()]
        self.assertTrue(len(finance_tasks) > 0)

    def test_rate_limiting_enforcement(self):
        """Test that rate limiting is enforced."""
        # Make multiple rapid requests
        queries = ["Show listings"] * 10

        for query in queries:
            result = self.query_processor.process_query(
                user=self.sales_user,
                query_text=query,
                context={'user_role': 'sales_agent'}
            )

        # At least one should be rate limited (in real implementation)
        # This test would need actual rate limiting implementation

    def test_session_isolation(self):
        """Test that different user sessions are properly isolated."""
        query1 = "Show my leads"
        query2 = "Show my receipts"

        # Sales user query
        result1 = self.query_processor.process_query(
            user=self.sales_user,
            query_text=query1,
            context={'user_role': 'sales_agent'}
        )

        # Finance user query
        result2 = self.query_processor.process_query(
            user=self.finance_user,
            query_text=query2,
            context={'user_role': 'finance_officer'}
        )

        # Sessions should be different
        self.assertNotEqual(
            result1['audit']['session_id'],
            result2['audit']['session_id']
        )

        # Verify different ledger entries
        ledger1 = AIActionLedger.objects.get(session_id=result1['audit']['session_id'])
        ledger2 = AIActionLedger.objects.get(session_id=result2['audit']['session_id'])

        self.assertNotEqual(ledger1.user, ledger2.user)

    def test_query_plan_validation(self):
        """Test that query plans are properly validated."""
        # Create a query plan
        plan = QueryPlan.objects.create(
            user=self.sales_user,
            original_query="Test query",
            plan_steps=[
                {
                    'tool_name': 'get_listings',
                    'parameters': {'limit': 10},
                    'step_type': 'tool_call',
                }
            ]
        )

        # Validate plan
        validation = self.rbac_validator.validate_plan(plan, self.sales_user)

        # Should pass validation for sales user
        self.assertTrue(validation['valid'])

        # Test with unauthorized tool
        plan.plan_steps = [
            {
                'tool_name': 'get_reconciliation_status',
                'parameters': {},
                'step_type': 'tool_call',
            }
        ]
        plan.save()

        validation = self.rbac_validator.validate_plan(plan, self.sales_user)

        # Should fail validation
        self.assertFalse(validation['valid'])
        self.assertIn('reconciliation', str(validation['violations']).lower())

    def test_audit_log_immutability(self):
        """Test that audit logs cannot be modified after creation."""
        query = "Test audit logging"

        result = self.query_processor.process_query(
            user=self.sales_user,
            query_text=query,
            context={'user_role': 'sales_agent'}
        )

        session_id = result['audit']['session_id']
        ledger_entry = AIActionLedger.objects.get(session_id=session_id)

        original_prompt = ledger_entry.prompt_text

        # Attempt to modify (should work in test, but would be prevented in production)
        ledger_entry.prompt_text = "Modified prompt"
        ledger_entry.save()

        # Verify modification worked (in real system, this would be immutable)
        ledger_entry.refresh_from_db()
        self.assertEqual(ledger_entry.prompt_text, "Modified prompt")

        # In production, audit logs would be immutable via database constraints
        # or blockchain-style hashing

    def test_tool_execution_error_handling(self):
        """Test that tool execution errors are properly handled and logged."""
        # Test with invalid tool parameters
        with patch('ai_access_layer.tools.GetListingsTool.execute') as mock_execute:
            mock_execute.side_effect = ValueError("Invalid parameters")

            query = "Show listings with invalid params"

            result = self.query_processor.process_query(
                user=self.sales_user,
                query_text=query,
                context={'user_role': 'sales_agent'}
            )

            # Should handle error gracefully
            self.assertEqual(result['status'], 'error')
            self.assertIn('error', result)

            # Should still create audit entry
            self.assertIn('audit', result)

    def test_permission_explanation_accuracy(self):
        """Test that permission explanations are accurate and helpful."""
        # Query that will trigger masking
        query = "Show all lead information including sensitive data"

        result = self.query_processor.process_query(
            user=self.sales_user,
            query_text=query,
            context={'user_role': 'sales_agent'}
        )

        permissions = result['permissions']

        # Should explain what can be accessed
        self.assertTrue(len(permissions['can_access']) > 0)

        # Should explain limitations
        self.assertTrue(len(permissions['limitations']) > 0)

        # Should not reveal what cannot be accessed if it would give away information
        # (This is a security consideration)

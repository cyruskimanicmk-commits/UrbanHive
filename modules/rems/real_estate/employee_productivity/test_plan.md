# Test Plan for Employee Activity and Productivity Module

## Overview
This test plan ensures the module meets requirements for privacy, security, RBAC, and functionality. Tests cover unit, integration, and end-to-end scenarios.

## Unit Tests
### Event Validation and Allocation Logic
- **test_event_schema_validation**: Validate TelemetryEvent payload against schemas (SessionStarted_v1_0_0, etc.). Ensure required fields present and types correct.
- **test_idempotency**: Test duplicate event ingestion returns existing event without creating new.
- **test_task_time_allocation**: Verify time allocation to tasks during shifts. Check UnattributedTime creation when no tasks active.
- **test_idle_detection**: Test creation of UnattributedTime intervals from session events without workflow activity.
- **test_approval_workflow**: Test approval state transitions and dual control logic.

### Model Validations
- **test_work_item_anchor_uniqueness**: Ensure unique (user, anchor_id, anchor_type).
- **test_session_constraints**: Validate IP and device fields.
- **test_report_run_status_transitions**: Test status changes from running to completed/failed.

## Integration Tests
### RBAC and Export Controls
- **test_admin_console_access**: Verify Admin1/Admin2 can access AdminConsoleViewSet, others cannot.
- **test_telemetry_ingestion_rbac**: Test authenticated users can ingest events, scoped by permissions.
- **test_export_restriction**: Ensure only Admin1/Admin2 can generate and download exports.
- **test_dual_control_enforcement**: Test sensitive operations require both Admin1 and Admin2 approvals.
- **test_scope_enforcement**: Verify row-level security via user scopes.

### API Integrations
- **test_integration_layer_calls**: Mock integration layer APIs for telemetry ingestion.
- **test_outbox_processing**: Test outbox pattern for reliable event delivery.
- **test_webhook_security**: Validate signed webhook payloads for AI approvals.

## End-to-End Tests
### Report Generation and Drill-Down
- **test_daily_integrity_report**: Generate report, verify anomaly detection (failed logins, bottlenecks).
- **test_daily_productivity_report**: Check metrics aggregation (hours, tasks, UnattributedTime).
- **test_weekly_trends_report**: Validate county-wise normalization and comparisons.
- **test_monthly_action_pack**: Test recommendation generation and acceptance workflow.
- **test_drill_down_accuracy**: Verify drill-down queries return correct event references and summaries.
- **test_pdf_excel_exports**: Generate signed exports, verify integrity and content accuracy.
- **test_offline_buffering_sync**: Simulate desktop app buffering and sync to API.

## Performance and Security Tests
- **test_high_volume_ingestion**: Load test event ingestion with 1000+ events/sec.
- **test_audit_immutability**: Ensure telemetry events and access logs cannot be modified.
- **test_retention_policies**: Test data deletion after retention periods.
- **test_encryption_at_rest**: Verify sensitive data encrypted in database.

## Test Data Setup
- Create test users with Admin1, Admin2, Staff roles.
- Pre-populate TelemetryEvents, Sessions, WorkItems for realistic scenarios.
- Use factories for generating test data.

## Test Execution
- Run unit tests with pytest.
- Use pytest-django for integration and e2e tests.
- CI/CD pipeline runs all tests on commits.
- Manual testing for UI components (if any).

## Coverage Goals
- Unit tests: 90%+ coverage.
- Integration tests: All API endpoints and RBAC scenarios.
- E2E tests: Complete workflows from event ingestion to report export.

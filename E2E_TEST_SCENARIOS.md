# End-to-End Test Scenarios

This document defines comprehensive end-to-end test scenarios for the UrbanHive integrated real estate ecosystem, with a focus on posting integrity and reconciliation processes.

## Test Architecture

### Test Framework
- **Tool**: Playwright for UI testing, pytest for API testing
- **Database**: Isolated test database with pre-seeded data
- **Services**: Docker Compose for service orchestration
- **CI/CD**: GitHub Actions with parallel test execution

### Test Data Strategy
```python
# Test data fixtures
@pytest.fixture
def test_party(db):
    return Party.objects.create(
        email="test@example.com",
        phone="+254712345678",
        first_name="John",
        last_name="Doe"
    )

@pytest.fixture
def test_project(db):
    return Project.objects.create(
        name="Test Project",
        county="Nairobi",
        slug="test-project"
    )

@pytest.fixture
def test_plot(db, test_project):
    return Plot.objects.create(
        project=test_project,
        parcel_number="P001",
        plot_number="45",
        size_acres=0.5,
        legal_status="approved"
    )
```

## Core E2E Test Scenarios

### 1. Deal Creation to Payment Reconciliation

#### Scenario: Complete Deal Lifecycle
**Objective**: Verify end-to-end deal processing from creation to financial reconciliation

**Preconditions**:
- Test party exists
- Test project and plot exist
- Chart of accounts seeded
- Accounting period open

**Test Steps**:
1. **Create Deal via Desktop App**
   ```python
   # Simulate desktop app deal creation
   deal_data = {
       "party_id": test_party.id,
       "plot_id": test_plot.id,
       "total_price": 8000000,
       "payment_schedule": {
           "deposit_percent": 25,
           "months": 5
       }
   }
   response = api_client.post("/api/v1/deals", json=deal_data)
   assert response.status_code == 201
   deal_id = response.json()["id"]
   ```

2. **Verify Deal Creation Events**
   ```python
   # Check integration layer events
   events = get_events_for_entity("deal", deal_id)
   assert len([e for e in events if e["event_type"] == "ENTITY_CREATED"]) == 1
   assert len([e for e in events if e["event_type"] == "DealCreated"]) == 1
   ```

3. **Verify Financial Journal Creation**
   ```python
   # Check finance subsystem journal
   journals = Journal.objects.filter(
       source_module="real_estate",
       source_reference=str(deal_id)
   )
   assert journals.count() == 1
   journal = journals.first()
   assert journal.total_debit == journal.total_credit == 8000000
   ```

4. **Record Payment Receipt**
   ```python
   payment_data = {
       "deal_id": deal_id,
       "amount": 2000000,  # 25% deposit
       "method": "mpesa",
       "reference": "MPESA123456"
   }
   response = api_client.post(f"/api/v1/deals/{deal_id}/receipts", json=payment_data)
   assert response.status_code == 201
   ```

5. **Verify Payment Reconciliation**
   ```python
   # Check reconciliation journal
   receipts = Receipt.objects.filter(deal_id=deal_id)
   assert receipts.count() == 1
   receipt = receipts.first()

   payment_journals = Journal.objects.filter(
       source_module="real_estate",
       source_reference=str(receipt.id)
   )
   assert payment_journals.count() == 1

   # Verify double-entry integrity
   journal = payment_journals.first()
   assert journal.total_debit == journal.total_credit == 2000000

   # Check account balances
   receivable_balance = get_account_balance("1120")  # Accounts Receivable
   cash_balance = get_account_balance("1112")  # Bank Account
   assert receivable_balance == 6000000  # 8M - 2M
   assert cash_balance == 2000000
   ```

6. **Verify Cross-System Synchronization**
   ```python
   # Check desktop app sync
   desktop_deal = get_desktop_entity("deal", deal_id)
   assert desktop_deal["status"] == "active"
   assert desktop_deal["payments_received"] == 2000000

   # Check public website listing status
   listing = Listing.objects.get(plot=test_plot)
   assert listing.status == "published"  # Should remain published
   ```

### 2. Listing Publication Workflow

#### Scenario: Listing Creation and Publication
**Objective**: Test the complete listing publication workflow with approvals

**Preconditions**:
- Test project and plot exist
- Plot has readiness gate passed
- Sales manager user exists

**Test Steps**:
1. **Create Listing Draft**
   ```python
   listing_data = {
       "plot_id": test_plot.id,
       "category": "residential",
       "price": 8000000,
       "status": "draft"
   }
   response = api_client.post("/api/v1/listings", json=listing_data)
   assert response.status_code == 201
   listing_id = response.json()["id"]
   ```

2. **Submit for Approval**
   ```python
   approval_data = {
       "request_type": "listing_publish",
       "entity_type": "listing",
       "entity_id": listing_id,
       "justification": "Market rate pricing for residential plot"
   }
   response = api_client.post("/api/v1/approvals", json=approval_data)
   assert response.status_code == 201
   approval_id = response.json()["id"]
   ```

3. **Approve Listing Publication**
   ```python
   # Simulate project manager approval
   response = api_client.post(f"/api/v1/approvals/{approval_id}/decide", json={
       "decision": "approve",
       "justification": "Plot readiness confirmed"
   })
   assert response.status_code == 200
   ```

4. **Verify Listing Publication**
   ```python
   listing = Listing.objects.get(id=listing_id)
   assert listing.status == "published"
   assert listing.visibility == "public"

   # Check public website
   public_listing = get_public_listing(listing.public_id)
   assert public_listing["price"] == 8000000
   assert public_listing["status"] == "available"
   ```

5. **Verify Audit Trail**
   ```python
   audit_events = AuditEvent.objects.filter(
       entity_type="listing",
       entity_id=listing_id
   ).order_by("timestamp")

   event_types = [e.event_type for e in audit_events]
   assert "ENTITY_CREATED" in event_types
   assert "ApprovalRequested" in event_types
   assert "ApprovalGranted" in event_types
   assert "ENTITY_STATE_CHANGED" in event_types
   ```

### 3. Payment Plan and Installment Processing

#### Scenario: Flexible Payment Plan Execution
**Objective**: Test installment payment processing with arrears management

**Preconditions**:
- Active deal with payment schedule
- Multiple installments due

**Test Steps**:
1. **Process Installment Payment**
   ```python
   payment_data = {
       "deal_id": deal_id,
       "amount": 1600000,  # Monthly installment
       "method": "bank",
       "reference": "BANK123456",
       "installment_number": 1
   }
   response = api_client.post(f"/api/v1/deals/{deal_id}/receipts", json=payment_data)
   assert response.status_code == 201
   ```

2. **Verify Payment Allocation**
   ```python
   # Check payment application
   applications = ReceiptApplication.objects.filter(receipt__deal=deal_id)
   total_applied = sum(app.amount for app in applications)
   assert total_applied == 1600000

   # Verify installment status
   schedule = DealPaymentSchedule.objects.get(deal=deal_id)
   installment = schedule.line_items.get(installment_number=1)
   assert installment.status == "paid"
   ```

3. **Generate Arrears Reminder**
   ```python
   # Advance system date to create arrears
   overdue_installments = get_overdue_installments(deal_id)
   assert len(overdue_installments) > 0

   # Trigger reminder generation
   reminders = PaymentReminder.objects.filter(deal=deal_id)
   assert reminders.count() > 0
   ```

4. **Process Late Payment**
   ```python
   late_payment_data = {
       "deal_id": deal_id,
       "amount": 1680000,  # Installment + late fee
       "method": "mpesa",
       "reference": "MPESA789012",
       "late_fee": 80000
   }
   response = api_client.post(f"/api/v1/deals/{deal_id}/receipts", json=late_payment_data)
   ```

5. **Verify Arrears Resolution**
   ```python
   # Check arrears status
   arrears = Arrears.objects.filter(deal=deal_id, resolved=False)
   assert arrears.count() == 0

   # Verify late fee accounting
   late_fee_journals = Journal.objects.filter(
       description__icontains="late fee",
       source_reference=str(deal_id)
   )
   assert late_fee_journals.count() == 1
   ```

### 4. Financial Reconciliation Integrity

#### Scenario: Bank Reconciliation Process
**Objective**: Test bank statement reconciliation with posting integrity

**Preconditions**:
- Bank account with transactions
- Unreconciled receipts and payments

**Test Steps**:
1. **Import Bank Statement**
   ```python
   statement_data = {
       "account_id": bank_account.id,
       "statement_date": "2024-01-31",
       "transactions": [
           {
               "date": "2024-01-15",
               "description": "MPESA John Doe",
               "amount": 2000000,
               "reference": "MPESA123456"
           },
           {
               "date": "2024-01-20",
               "description": "Bank Transfer Jane Smith",
               "amount": -500000,  # Payment
               "reference": "BANK789012"
           }
       ]
   }
   response = api_client.post("/api/v1/finance/reconciliations/import", json=statement_data)
   assert response.status_code == 201
   ```

2. **Auto-Match Transactions**
   ```python
   # System should auto-match based on references
   reconciliation = BankReconciliation.objects.filter(
       account=bank_account,
       statement_date="2024-01-31"
   ).first()

   matched_items = BankReconciliationLine.objects.filter(
       reconciliation=reconciliation,
       match_type="exact"
   )
   assert matched_items.count() == 1  # MPESA transaction
   ```

3. **Manual Reconciliation**
   ```python
   # Manually match remaining transaction
   unmatched = BankReconciliationLine.objects.filter(
       reconciliation=reconciliation,
       match_type__isnull=True
   ).first()

   manual_match_data = {
       "reconciliation_line_id": unmatched.id,
       "journal_entry_id": payment_journal.id,
       "amount": 500000
   }
   response = api_client.post("/api/v1/finance/reconciliations/match", json=manual_match_data)
   assert response.status_code == 200
   ```

4. **Complete Reconciliation**
   ```python
   response = api_client.post(f"/api/v1/finance/reconciliations/{reconciliation.id}/complete")
   assert response.status_code == 200

   reconciliation.refresh_from_db()
   assert reconciliation.status == "completed"
   ```

5. **Verify Balance Integrity**
   ```python
   # Check bank account balance
   final_balance = get_account_balance(bank_account.code)
   expected_balance = opening_balance + sum(t["amount"] for t in statement_data["transactions"])
   assert final_balance == expected_balance

   # Verify no unreconciled differences
   unreconciled_amount = BankReconciliationLine.objects.filter(
       reconciliation=reconciliation,
       reconciled_amount__lt__abs=F('statement_amount')
   ).aggregate(total=Sum('statement_amount') - Sum('reconciled_amount'))['total']
   assert unreconciled_amount == 0
   ```

### 5. Project Closure and Archive

#### Scenario: Project Lifecycle Completion
**Objective**: Test project closure workflow with data archiving

**Preconditions**:
- Project with completed deals
- All plots sold or archived
- Closure pack approved

**Test Steps**:
1. **Initiate Project Closure**
   ```python
   closure_data = {
       "project_id": test_project.id,
       "closure_reason": "All plots sold",
       "expected_closure_date": "2024-02-01"
   }
   response = api_client.post("/api/v1/projects/closure/initiate", json=closure_data)
   assert response.status_code == 201
   ```

2. **Generate Closure Tasks**
   ```python
   tasks = Task.objects.filter(
       process_type="project_closure",
       process_id=str(test_project.id)
   )
   required_tasks = ["inventory_reconciliation", "finance_settlement", "document_archive"]
   for task_name in required_tasks:
       assert tasks.filter(task_type=task_name).exists()
   ```

3. **Complete Closure Tasks**
   ```python
   for task in tasks:
       task.status = "completed"
       task.completed_at = timezone.now()
       task.save()
   ```

4. **Execute Project Closure**
   ```python
   response = api_client.post(f"/api/v1/projects/{test_project.id}/closure/execute")
   assert response.status_code == 200

   test_project.refresh_from_db()
   assert test_project.state == "closed"
   ```

5. **Verify Listing Unpublication**
   ```python
   project_listings = Listing.objects.filter(plot__project=test_project)
   for listing in project_listings:
       assert listing.visibility == "archived"
       assert listing.status == "unpublished"
   ```

6. **Verify Data Archival**
   ```python
   # Check audit events for archival
   archive_events = AuditEvent.objects.filter(
       entity_type="project",
       entity_id=test_project.id,
       event_type="ProjectArchived"
   )
   assert archive_events.count() == 1

   # Verify read-only access
   with pytest.raises(ValidationError):
       test_project.name = "Modified Name"
       test_project.save()
   ```

## Performance and Load Testing

### Concurrent Transaction Processing
```python
@pytest.mark.load
def test_concurrent_deal_processing():
    """Test processing multiple deals simultaneously"""
    deals_data = [generate_deal_data() for _ in range(50)]

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(create_deal, data) for data in deals_data]
        results = [f.result() for f in concurrent.futures.as_completed(futures)]

    assert all(r["status"] == "success" for r in results)

    # Verify no duplicate postings
    total_journals = Journal.objects.filter(
        source_module="real_estate",
        journal_type="SALE"
    ).count()
    assert total_journals == 50

    # Verify balance integrity
    total_receivable = get_account_balance("1120")
    expected_receivable = sum(d["total_price"] for d in deals_data)
    assert total_receivable == expected_receivable
```

### High-Volume Reconciliation
```python
@pytest.mark.load
def test_high_volume_reconciliation():
    """Test reconciling 1000+ transactions"""
    # Generate test transactions
    transactions = generate_test_transactions(1000)

    start_time = time.time()
    reconciliation_id = perform_bulk_reconciliation(transactions)
    end_time = time.time()

    # Performance assertion
    assert (end_time - start_time) < 300  # 5 minutes max

    # Accuracy assertion
    reconciliation = BankReconciliation.objects.get(id=reconciliation_id)
    assert reconciliation.status == "completed"
    assert reconciliation.differences == 0
```

## Test Automation

### CI/CD Integration
```yaml
# .github/workflows/e2e-tests.yml
name: E2E Tests
on: [push, pull_request]
jobs:
  e2e:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:13
        env:
          POSTGRES_PASSWORD: test
      redis:
        image: redis:6
    steps:
      - uses: actions/checkout@v2
      - name: Setup Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.9'
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install -r requirements-dev.txt
      - name: Run migrations
        run: python manage.py migrate
      - name: Seed test data
        run: python manage.py seed_test_data
      - name: Run E2E tests
        run: pytest tests/e2e/ --maxfail=5 --tb=short
      - name: Upload test results
        uses: actions/upload-artifact@v2
        with:
          name: test-results
          path: test-results/
```

### Test Data Management
- **Isolated Databases**: Each test run gets clean database
- **Minimal Fixtures**: Only create necessary test data
- **Cleanup**: Automatic cleanup after test completion
- **Reusability**: Shared fixtures for common test data

### Monitoring and Reporting
- **Test Metrics**: Pass/fail rates, execution times
- **Failure Analysis**: Detailed logs for failed tests
- **Regression Detection**: Alert on new failures
- **Performance Tracking**: Historical performance data

These E2E test scenarios ensure the integrity of financial postings, proper reconciliation processes, and end-to-end business workflows across the entire UrbanHive ecosystem.

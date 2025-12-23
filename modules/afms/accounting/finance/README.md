# Finance & Accounting Subsystem

Complete Finance and Accounting solution for UrbanHive - Kenya-based land selling operations.

## 🚀 Quick Start

### 1. Installation

```bash
# Add 'finance' to INSTALLED_APPS in settings.py
INSTALLED_APPS = [
    ...
    'finance',
    'rest_framework',
    'django_filters',
]

# Include finance URLs in main urls.py
urlpatterns = [
    ...
    path('api/finance/', include('finance.urls')),
]
```

### 2. Run Migrations

```bash
python manage.py makemigrations finance
python manage.py migrate finance
```

### 3. Seed Chart of Accounts

```bash
python manage.py seed_chart_of_accounts
```

### 4. Create Accounting Periods

```bash
python manage.py shell
>>> from finance.models import AccountingPeriod
>>> from datetime import date
>>> AccountingPeriod.objects.create(
...     year=2025,
...     period_number=12,
...     period_name='December 2025',
...     start_date=date(2025, 12, 1),
...     end_date=date(2025, 12, 31),
...     status='OPEN'
... )
```

### 5. Access API

```bash
# Start server
python manage.py runserver

# Access API at http://localhost:8000/api/finance/v1/
```

## 📚 Documentation

- **Architecture**: `FINANCE_ARCHITECTURE.md`
- **API Specification**: `FINANCE_OPENAPI_SPEC.yaml`
- **Runbook**: `FINANCE_RUNBOOK.md`
- **Implementation Summary**: `FINANCE_IMPLEMENTATION_SUMMARY.md`

## ✨ Features

✅ Complete chart of accounts with segments  
✅ Double-entry journal engine  
✅ Customer lifecycle (quotations → receipts)  
✅ M-Pesa reconciliation  
✅ Bank reconciliation  
✅ Approval workflows  
✅ Period controls  
✅ Financial reporting  
✅ Tax compliance (Kenya)  
✅ Offline sync  
✅ Complete audit trail  

## 🧪 Testing

```bash
# Run all tests
pytest finance/tests/

# Run with coverage
pytest --cov=finance finance/tests/

# Run specific test
pytest finance/tests/test_journal.py
```

## 📖 Usage Examples

### Create a Journal

```python
from finance.services import JournalService

journal_data = {
    'journal_date': '2025-12-19',
    'journal_type': 'SALE',
    'description': 'Land sale',
}

lines_data = [
    {
        'account_id': ar_account.id,
        'debit_amount': 100000,
        'credit_amount': 0,
        'description': 'AR debit',
    },
    {
        'account_id': revenue_account.id,
        'debit_amount': 0,
        'credit_amount': 100000,
        'description': 'Revenue credit',
    },
]

journal = JournalService.create_journal(journal_data, lines_data, user)
JournalService.post_journal(journal.id, user)
```

### Generate Trial Balance

```python
from finance.reporting import TrialBalanceReport

report = TrialBalanceReport(period_id=period.id)
data = report.generate()
report.export_to_excel('trial_balance.xlsx')
```

### M-Pesa Reconciliation

```python
from finance.services import ReconciliationService

recon = ReconciliationService.create_mpesa_reconciliation(
    mpesa_account_id,
    period_start,
    period_end,
    user
)

matched_count = recon.run_auto_matching()
```

## 🔑 API Authentication

```bash
# Get JWT token
curl -X POST http://localhost:8000/api/token/ \
  -d "username=admin&password=password"

# Use token
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/finance/v1/accounts/
```

## 📊 Key Models

- **Account**: Chart of accounts
- **Journal**: Journal entries
- **TaxInvoice**: Customer invoices
- **Receipt**: Payment receipts
- **MPesaTransaction**: M-Pesa transactions
- **BankReconciliation**: Bank reconciliations
- **AccountingPeriod**: Fiscal periods
- **ApprovalWorkflow**: Approval workflows

## 🔧 Configuration

### Settings

```python
# Add to settings.py

# Finance settings
FINANCE_SETTINGS = {
    'DEFAULT_CURRENCY': 'KES',
    'VAT_RATE': 0.16,
    'CORPORATE_TAX_RATE': 0.30,
    'STAMP_DUTY_RATE': 0.04,
}
```

### Environment Variables

```bash
# .env
DATABASE_URL=postgresql://user:pass@localhost/urbanhive
REDIS_URL=redis://localhost:6379/0
```

## 🚨 Troubleshooting

### Journal Won't Post

```python
# Check balance
journal.validate_balance()

# Check period status
journal.period.status  # Must be 'OPEN'
```

### M-Pesa Not Matching

```python
# Get suggestions
from finance.services import ReconciliationService
matches = ReconciliationService.suggest_receipt_matches(transaction_id)
```

## 📞 Support

- Documentation: See docs above
- Issues: Create issue in repository
- Email: support@urbanhive.com

## 📄 License

Proprietary - UrbanHive Ltd.

## 🙏 Credits

Developed for UrbanHive by the Development Team.

---

**Version**: 1.0.0  
**Last Updated**: December 19, 2025  
**Status**: Production Ready ✅






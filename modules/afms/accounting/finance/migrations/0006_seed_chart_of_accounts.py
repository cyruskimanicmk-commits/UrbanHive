# Migration to seed chart of accounts for Kenya real estate

from django.db import migrations
from decimal import Decimal


def seed_chart_of_accounts(apps, schema_editor):
    """Seed comprehensive chart of accounts for Kenya real estate business."""
    Account = apps.get_model('finance', 'Account')

    # Clear existing accounts if any
    Account.objects.all().delete()

    # Chart of Accounts structure
    accounts_data = [
        # ASSETS
        {'code': '1000', 'name': 'ASSETS', 'type': 'asset', 'subtype': 'header'},
        {'code': '1100', 'name': 'Current Assets', 'type': 'asset', 'subtype': 'current', 'parent_code': '1000'},
        {'code': '1110', 'name': 'Cash and Cash Equivalents', 'type': 'asset', 'subtype': 'cash', 'parent_code': '1100'},
        {'code': '1111', 'name': 'Petty Cash', 'type': 'asset', 'subtype': 'cash', 'parent_code': '1110'},
        {'code': '1112', 'name': 'Bank Account - KCB Main', 'type': 'asset', 'subtype': 'cash', 'parent_code': '1110'},
        {'code': '1113', 'name': 'Bank Account - Equity', 'type': 'asset', 'subtype': 'cash', 'parent_code': '1110'},
        {'code': '1114', 'name': 'M-Pesa Business Account', 'type': 'asset', 'subtype': 'cash', 'parent_code': '1110'},
        {'code': '1120', 'name': 'Accounts Receivable', 'type': 'asset', 'subtype': 'receivable', 'parent_code': '1100'},
        {'code': '1121', 'name': 'Trade Receivables', 'type': 'asset', 'subtype': 'receivable', 'parent_code': '1120'},
        {'code': '1122', 'name': 'Retention Receivables', 'type': 'asset', 'subtype': 'receivable', 'parent_code': '1120'},
        {'code': '1130', 'name': 'Inventory', 'type': 'asset', 'subtype': 'inventory', 'parent_code': '1100'},
        {'code': '1131', 'name': 'Land Inventory', 'type': 'asset', 'subtype': 'inventory', 'parent_code': '1130'},
        {'code': '1132', 'name': 'Development Inventory', 'type': 'asset', 'subtype': 'inventory', 'parent_code': '1130'},

        {'code': '1200', 'name': 'Fixed Assets', 'type': 'asset', 'subtype': 'fixed', 'parent_code': '1000'},
        {'code': '1210', 'name': 'Property, Plant and Equipment', 'type': 'asset', 'subtype': 'fixed', 'parent_code': '1200'},
        {'code': '1211', 'name': 'Land and Buildings', 'type': 'asset', 'subtype': 'property', 'parent_code': '1210'},
        {'code': '1212', 'name': 'Office Equipment', 'type': 'asset', 'subtype': 'equipment', 'parent_code': '1210'},
        {'code': '1213', 'name': 'Vehicles', 'type': 'asset', 'subtype': 'equipment', 'parent_code': '1210'},
        {'code': '1214', 'name': 'Computer Equipment', 'type': 'asset', 'subtype': 'equipment', 'parent_code': '1210'},
        {'code': '1220', 'name': 'Accumulated Depreciation', 'type': 'asset', 'subtype': 'contra_asset', 'parent_code': '1200'},

        # LIABILITIES
        {'code': '2000', 'name': 'LIABILITIES', 'type': 'liability', 'subtype': 'header'},
        {'code': '2100', 'name': 'Current Liabilities', 'type': 'liability', 'subtype': 'current', 'parent_code': '2000'},
        {'code': '2110', 'name': 'Accounts Payable', 'type': 'liability', 'subtype': 'payable', 'parent_code': '2100'},
        {'code': '2111', 'name': 'Trade Payables', 'type': 'liability', 'subtype': 'payable', 'parent_code': '2110'},
        {'code': '2112', 'name': 'Professional Fees Payable', 'type': 'liability', 'subtype': 'payable', 'parent_code': '2110'},
        {'code': '2120', 'name': 'Customer Deposits', 'type': 'liability', 'subtype': 'deposit', 'parent_code': '2100'},
        {'code': '2130', 'name': 'Taxes Payable', 'type': 'liability', 'subtype': 'tax', 'parent_code': '2100'},
        {'code': '2131', 'name': 'VAT Payable', 'type': 'liability', 'subtype': 'tax', 'parent_code': '2130'},
        {'code': '2132', 'name': 'Income Tax Payable', 'type': 'liability', 'subtype': 'tax', 'parent_code': '2130'},
        {'code': '2140', 'name': 'Loans and Borrowings', 'type': 'liability', 'subtype': 'loan', 'parent_code': '2100'},
        {'code': '2141', 'name': 'Bank Loans', 'type': 'liability', 'subtype': 'loan', 'parent_code': '2140'},

        # EQUITY
        {'code': '3000', 'name': 'EQUITY', 'type': 'equity', 'subtype': 'header'},
        {'code': '3100', 'name': 'Share Capital', 'type': 'equity', 'subtype': 'capital', 'parent_code': '3000'},
        {'code': '3200', 'name': 'Retained Earnings', 'type': 'equity', 'subtype': 'retained', 'parent_code': '3000'},
        {'code': '3300', 'name': 'Accumulated Other Comprehensive Income', 'type': 'equity', 'subtype': 'comprehensive', 'parent_code': '3000'},

        # REVENUE
        {'code': '4000', 'name': 'REVENUE', 'type': 'revenue', 'subtype': 'header'},
        {'code': '4100', 'name': 'Sales Revenue', 'type': 'revenue', 'subtype': 'sales', 'parent_code': '4000'},
        {'code': '4110', 'name': 'Land Sales Revenue', 'type': 'revenue', 'subtype': 'land_sales', 'parent_code': '4100'},
        {'code': '4111', 'name': 'Residential Land Sales', 'type': 'revenue', 'subtype': 'land_sales', 'parent_code': '4110'},
        {'code': '4112', 'name': 'Commercial Land Sales', 'type': 'revenue', 'subtype': 'land_sales', 'parent_code': '4110'},
        {'code': '4113', 'name': 'Agricultural Land Sales', 'type': 'revenue', 'subtype': 'land_sales', 'parent_code': '4110'},
        {'code': '4120', 'name': 'Commission Income', 'type': 'revenue', 'subtype': 'commission', 'parent_code': '4100'},
        {'code': '4130', 'name': 'Other Revenue', 'type': 'revenue', 'subtype': 'other', 'parent_code': '4000'},
        {'code': '4131', 'name': 'Interest Income', 'type': 'revenue', 'subtype': 'interest', 'parent_code': '4130'},

        # EXPENSES
        {'code': '5000', 'name': 'EXPENSES', 'type': 'expense', 'subtype': 'header'},
        {'code': '5100', 'name': 'Cost of Sales', 'type': 'expense', 'subtype': 'cost_of_sales', 'parent_code': '5000'},
        {'code': '5110', 'name': 'Land Acquisition Cost', 'type': 'expense', 'subtype': 'acquisition', 'parent_code': '5100'},
        {'code': '5120', 'name': 'Development Costs', 'type': 'expense', 'subtype': 'development', 'parent_code': '5100'},

        {'code': '5200', 'name': 'Operating Expenses', 'type': 'expense', 'subtype': 'operating', 'parent_code': '5000'},
        {'code': '5210', 'name': 'Marketing and Sales', 'type': 'expense', 'subtype': 'marketing', 'parent_code': '5200'},
        {'code': '5211', 'name': 'Advertising', 'type': 'expense', 'subtype': 'marketing', 'parent_code': '5210'},
        {'code': '5212', 'name': 'Sales Commissions', 'type': 'expense', 'subtype': 'marketing', 'parent_code': '5210'},
        {'code': '5213', 'name': 'Website and Digital Marketing', 'type': 'expense', 'subtype': 'marketing', 'parent_code': '5210'},

        {'code': '5220', 'name': 'Administrative Expenses', 'type': 'expense', 'subtype': 'admin', 'parent_code': '5200'},
        {'code': '5221', 'name': 'Salaries and Wages', 'type': 'expense', 'subtype': 'salaries', 'parent_code': '5220'},
        {'code': '5222', 'name': 'Rent and Utilities', 'type': 'expense', 'subtype': 'overhead', 'parent_code': '5220'},
        {'code': '5223', 'name': 'Office Supplies', 'type': 'expense', 'subtype': 'overhead', 'parent_code': '5220'},
        {'code': '5224', 'name': 'Insurance', 'type': 'expense', 'subtype': 'overhead', 'parent_code': '5220'},
        {'code': '5225', 'name': 'Professional Fees', 'type': 'expense', 'subtype': 'professional', 'parent_code': '5220'},

        {'code': '5230', 'name': 'Field Operations', 'type': 'expense', 'subtype': 'field', 'parent_code': '5200'},
        {'code': '5231', 'name': 'Surveying Costs', 'type': 'expense', 'subtype': 'field', 'parent_code': '5230'},
        {'code': '5232', 'name': 'Beacon Installation', 'type': 'expense', 'subtype': 'field', 'parent_code': '5230'},
        {'code': '5233', 'name': 'Transportation', 'type': 'expense', 'subtype': 'field', 'parent_code': '5230'},

        {'code': '5240', 'name': 'Depreciation and Amortization', 'type': 'expense', 'subtype': 'depreciation', 'parent_code': '5200'},
        {'code': '5250', 'name': 'Finance Costs', 'type': 'expense', 'subtype': 'finance', 'parent_code': '5200'},
        {'code': '5251', 'name': 'Interest Expense', 'type': 'expense', 'subtype': 'finance', 'parent_code': '5250'},
    ]

    # Create accounts with proper hierarchy
    created_accounts = {}

    for account_data in accounts_data:
        parent = None
        if 'parent_code' in account_data:
            parent = created_accounts.get(account_data['parent_code'])

        account = Account.objects.create(
            code=account_data['code'],
            name=account_data['name'],
            type=account_data['type'],
            subtype=account_data.get('subtype', ''),
            parent=parent,
            is_active=True
        )
        created_accounts[account_data['code']] = account


def reverse_seed_chart_of_accounts(apps, schema_editor):
    """Remove seeded chart of accounts."""
    Account = apps.get_model('finance', 'Account')
    Account.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ('finance', '0005_receipt_application'),
    ]

    operations = [
        migrations.RunPython(
            seed_chart_of_accounts,
            reverse_seed_chart_of_accounts
        ),
    ]

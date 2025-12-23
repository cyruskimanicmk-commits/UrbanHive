"""Management command to seed chart of accounts for Kenya land operations."""

from django.core.management.base import BaseCommand
from django.db import transaction

from finance.models import (
    AccountType,
    Account,
    LocationSegment,
    ProjectSegment,
    CostCenter,
)
from finance.constants import AccountType as AccountTypeEnum


class Command(BaseCommand):
    help = 'Seed chart of accounts for Kenya land selling operations'
    
    def handle(self, *args, **options):
        self.stdout.write('Seeding chart of accounts...')
        
        with transaction.atomic():
            self._create_account_types()
            self._create_locations()
            self._create_cost_centers()
            self._create_accounts()
        
        self.stdout.write(self.style.SUCCESS('Successfully seeded chart of accounts'))
    
    def _create_account_types(self):
        """Create account types."""
        account_types = [
            (AccountTypeEnum.ASSET, 'Asset', 'DEBIT'),
            (AccountTypeEnum.LIABILITY, 'Liability', 'CREDIT'),
            (AccountTypeEnum.EQUITY, 'Equity', 'CREDIT'),
            (AccountTypeEnum.REVENUE, 'Revenue', 'CREDIT'),
            (AccountTypeEnum.EXPENSE, 'Expense', 'DEBIT'),
        ]
        
        for code, name, normal_balance in account_types:
            AccountType.objects.get_or_create(
                code=code,
                defaults={'name': name, 'normal_balance': normal_balance}
            )
    
    def _create_locations(self):
        """Create location segments."""
        locations = [
            ('KCK', 'Machakos', 'Machakos County'),
            ('MTT', 'Matuu', 'Machakos County'),
            ('JUJ', 'Juja Farm', 'Kiambu County'),
            ('RRU', 'Ruiru', 'Kiambu County'),
            ('GTD', 'Gatundu', 'Kiambu County'),
            ('NRB', 'Nairobi', 'Nairobi County'),
        ]
        
        for code, name, region in locations:
            LocationSegment.objects.get_or_create(
                code=code,
                defaults={'name': name, 'region': region, 'is_active': True}
            )
    
    def _create_cost_centers(self):
        """Create cost centers."""
        cost_centers = [
            ('CC-SALES', 'Sales Department', 'Sales and marketing operations'),
            ('CC-ADMIN', 'Administration', 'Administrative operations'),
            ('CC-FIN', 'Finance', 'Finance and accounting'),
            ('CC-OPS', 'Operations', 'Operational activities'),
        ]
        
        for code, name, description in cost_centers:
            CostCenter.objects.get_or_create(
                code=code,
                defaults={'name': name, 'description': description, 'is_active': True}
            )
    
    def _create_accounts(self):
        """Create chart of accounts."""
        asset_type = AccountType.objects.get(code=AccountTypeEnum.ASSET)
        liability_type = AccountType.objects.get(code=AccountTypeEnum.LIABILITY)
        equity_type = AccountType.objects.get(code=AccountTypeEnum.EQUITY)
        revenue_type = AccountType.objects.get(code=AccountTypeEnum.REVENUE)
        expense_type = AccountType.objects.get(code=AccountTypeEnum.EXPENSE)
        
        accounts = [
            # ASSETS (1000-1999)
            ('1000', 'ASSETS', asset_type, None, 'Main assets account'),
            ('1100', 'Current Assets', asset_type, None, 'Current assets'),
            ('1110', 'Cash and Cash Equivalents', asset_type, None, 'Cash accounts'),
            ('1110-001', 'Petty Cash - Head Office', asset_type, None, 'Petty cash'),
            ('1110-002', 'Petty Cash - Machakos', asset_type, None, 'Petty cash'),
            ('1120', 'Bank Accounts', asset_type, None, 'Bank accounts'),
            ('1120-001', 'KCB Current Account', asset_type, None, 'KCB bank account'),
            ('1120-002', 'Equity Bank Current Account', asset_type, None, 'Equity bank'),
            ('1130', 'M-Pesa Accounts', asset_type, None, 'M-Pesa accounts'),
            ('1130-001', 'M-Pesa Paybill', asset_type, None, 'M-Pesa paybill'),
            ('1130-002', 'M-Pesa Till', asset_type, None, 'M-Pesa till'),
            ('1200', 'Accounts Receivable', asset_type, None, 'AR control account', True),
            ('1200-001', 'Trade Debtors', asset_type, None, 'Customer receivables'),
            ('1300', 'Land Inventory', asset_type, None, 'Land inventory'),
            ('1300-KCK', 'Land Inventory - Machakos', asset_type, None, 'Machakos parcels'),
            ('1300-JUJ', 'Land Inventory - Juja', asset_type, None, 'Juja parcels'),
            ('1300-RRU', 'Land Inventory - Ruiru', asset_type, None, 'Ruiru parcels'),
            ('1400', 'Prepaid Expenses', asset_type, None, 'Prepaid expenses'),
            ('1500', 'Fixed Assets', asset_type, None, 'Fixed assets'),
            ('1510', 'Property, Plant & Equipment', asset_type, None, 'PPE'),
            ('1520', 'Office Equipment', asset_type, None, 'Office equipment'),
            ('1530', 'Motor Vehicles', asset_type, None, 'Vehicles'),
            ('1590', 'Accumulated Depreciation', asset_type, None, 'Depreciation'),
            
            # LIABILITIES (2000-2999)
            ('2000', 'LIABILITIES', liability_type, None, 'Main liabilities'),
            ('2100', 'Current Liabilities', liability_type, None, 'Current liabilities'),
            ('2110', 'Accounts Payable', liability_type, None, 'AP control account', True),
            ('2200', 'Customer Deposits', liability_type, None, 'Customer deposits'),
            ('2300', 'Tax Liabilities', liability_type, None, 'Tax payables'),
            ('2310', 'VAT Payable', liability_type, None, 'Output VAT'),
            ('2320', 'VAT Receivable', liability_type, None, 'Input VAT'),
            ('2330', 'PAYE Payable', liability_type, None, 'PAYE tax'),
            ('2340', 'Corporate Tax Payable', liability_type, None, 'Corporate tax'),
            ('2400', 'Accrued Expenses', liability_type, None, 'Accrued expenses'),
            ('2500', 'Long-term Liabilities', liability_type, None, 'Long-term debt'),
            
            # EQUITY (3000-3999)
            ('3000', 'EQUITY', equity_type, None, 'Shareholders equity'),
            ('3100', 'Share Capital', equity_type, None, 'Share capital'),
            ('3200', 'Retained Earnings', equity_type, None, 'Retained earnings'),
            ('3300', 'Current Year Earnings', equity_type, None, 'P&L for year'),
            
            # REVENUE (4000-4999)
            ('4000', 'REVENUE', revenue_type, None, 'Main revenue'),
            ('4100', 'Sales Revenue', revenue_type, None, 'Land sales'),
            ('4110', 'Land Sales - Machakos', revenue_type, None, 'Machakos sales'),
            ('4120', 'Land Sales - Juja', revenue_type, None, 'Juja sales'),
            ('4130', 'Land Sales - Ruiru', revenue_type, None, 'Ruiru sales'),
            ('4200', 'Other Revenue', revenue_type, None, 'Other income'),
            ('4210', 'Commission Income', revenue_type, None, 'Commission'),
            ('4220', 'Interest Income', revenue_type, None, 'Interest'),
            
            # EXPENSES (5000-9999)
            ('5000', 'COST OF SALES', expense_type, None, 'Cost of sales'),
            ('5100', 'Cost of Land Sold', expense_type, None, 'Land cost'),
            ('5200', 'Direct Sales Costs', expense_type, None, 'Direct costs'),
            ('6000', 'OPERATING EXPENSES', expense_type, None, 'Operating expenses'),
            ('6100', 'Salaries and Wages', expense_type, None, 'Staff costs'),
            ('6110', 'Sales Salaries', expense_type, None, 'Sales staff'),
            ('6120', 'Admin Salaries', expense_type, None, 'Admin staff'),
            ('6200', 'Sales & Marketing', expense_type, None, 'Marketing costs'),
            ('6210', 'Advertising', expense_type, None, 'Advertising'),
            ('6220', 'Marketing Materials', expense_type, None, 'Marketing materials'),
            ('6300', 'Commission Expense', expense_type, None, 'Sales commissions'),
            ('6400', 'Rent and Utilities', expense_type, None, 'Rent and utilities'),
            ('6500', 'Office Expenses', expense_type, None, 'Office expenses'),
            ('6600', 'Travel and Transport', expense_type, None, 'Travel costs'),
            ('6700', 'Professional Fees', expense_type, None, 'Professional fees'),
            ('6710', 'Legal Fees', expense_type, None, 'Legal'),
            ('6720', 'Accounting Fees', expense_type, None, 'Accounting'),
            ('6800', 'Depreciation', expense_type, None, 'Depreciation expense'),
            ('7000', 'OTHER EXPENSES', expense_type, None, 'Other expenses'),
            ('7100', 'Interest Expense', expense_type, None, 'Interest'),
            ('7200', 'Bank Charges', expense_type, None, 'Bank charges'),
            ('8000', 'TAX EXPENSE', expense_type, None, 'Tax expense'),
            ('8100', 'Corporate Tax', expense_type, None, 'Corporate tax expense'),
        ]
        
        for code, name, account_type, parent_code, description, *control in accounts:
            is_control = control[0] if control else False
            Account.objects.get_or_create(
                code=code,
                defaults={
                    'name': name,
                    'account_type': account_type,
                    'description': description,
                    'is_active': True,
                    'is_control_account': is_control,
                }
            )
        
        self.stdout.write(f'Created {len(accounts)} accounts')






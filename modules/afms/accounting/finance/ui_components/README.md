# Finance UI Components

This directory contains React/TypeScript UI components for the Finance subsystem.

## Component Structure

```
ui_components/
├── JournalEntry/
│   ├── JournalEntryForm.tsx
│   ├── JournalLineTable.tsx
│   └── BalanceCheck.tsx
├── Invoicing/
│   ├── InvoiceForm.tsx
│   ├── InvoiceList.tsx
│   └── InvoiceDetail.tsx
├── Receipts/
│   ├── ReceiptForm.tsx
│   ├── ReceiptList.tsx
│   └── ReceiptPrinter.tsx
├── Reconciliation/
│   ├── BankReconciliationForm.tsx
│   ├── MPesaMatchingTable.tsx
│   └── ReconciliationSummary.tsx
├── Reports/
│   ├── TrialBalance.tsx
│   ├── IncomeStatement.tsx
│   ├── BalanceSheet.tsx
│   └── AgedReceivables.tsx
├── PeriodClose/
│   ├── PeriodCloseWizard.tsx
│   ├── ChecklistTable.tsx
│   └── ClosingJournals.tsx
└── Approvals/
    ├── ApprovalWorkflowList.tsx
    ├── ApprovalStageCard.tsx
    └── ApprovalHistory.tsx
```

## Example Component: JournalEntryForm.tsx

```typescript
import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { ApiClient } from '@/lib/api';

interface JournalLine {
  account_id: string;
  debit_amount: number;
  credit_amount: number;
  description: string;
}

interface JournalFormData {
  journal_date: string;
  journal_type: string;
  description: string;
  lines: JournalLine[];
}

export const JournalEntryForm: React.FC = () => {
  const { register, handleSubmit, watch } = useForm<JournalFormData>();
  const [lines, setLines] = useState<JournalLine[]>([]);
  const [balance, setBalance] = useState({ debits: 0, credits: 0 });

  const addLine = () => {
    setLines([...lines, {
      account_id: '',
      debit_amount: 0,
      credit_amount: 0,
      description: ''
    }]);
  };

  const updateBalance = () => {
    const debits = lines.reduce((sum, line) => sum + line.debit_amount, 0);
    const credits = lines.reduce((sum, line) => sum + line.credit_amount, 0);
    setBalance({ debits, credits });
  };

  const onSubmit = async (data: JournalFormData) => {
    try {
      const response = await ApiClient.post('/finance/v1/journals/', {
        ...data,
        lines
      });
      alert('Journal created successfully');
    } catch (error) {
      alert('Error creating journal');
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)}>
      <div>
        <label>Journal Date</label>
        <input type="date" {...register('journal_date')} required />
      </div>

      <div>
        <label>Journal Type</label>
        <select {...register('journal_type')} required>
          <option value="SALE">Sale</option>
          <option value="RECEIPT">Receipt</option>
          <option value="PAYMENT">Payment</option>
        </select>
      </div>

      <div>
        <label>Description</label>
        <textarea {...register('description')} required />
      </div>

      <div>
        <h3>Journal Lines</h3>
        <button type="button" onClick={addLine}>Add Line</button>
        
        <table>
          <thead>
            <tr>
              <th>Account</th>
              <th>Debit</th>
              <th>Credit</th>
              <th>Description</th>
            </tr>
          </thead>
          <tbody>
            {lines.map((line, index) => (
              <tr key={index}>
                <td><AccountSelect value={line.account_id} /></td>
                <td><input type="number" value={line.debit_amount} /></td>
                <td><input type="number" value={line.credit_amount} /></td>
                <td><input type="text" value={line.description} /></td>
              </tr>
            ))}
          </tbody>
        </table>

        <div className={balance.debits === balance.credits ? 'balanced' : 'unbalanced'}>
          Debits: {balance.debits} | Credits: {balance.credits}
          {balance.debits === balance.credits ? ' ✓ Balanced' : ' ✗ Not Balanced'}
        </div>
      </div>

      <button type="submit" disabled={balance.debits !== balance.credits}>
        Create Journal
      </button>
    </form>
  );
};
```

## Desktop App (Electron)

The desktop app uses the same React components but with:
- Local SQLite database
- Background sync service
- Offline-first data access
- Conflict resolution UI

## Development

```bash
# Install dependencies
npm install

# Run development server
npm run dev

# Build for production
npm run build

# Run tests
npm test
```

## API Integration

All components use the centralized API client:

```typescript
import { ApiClient } from '@/lib/api';

// Create journal
await ApiClient.post('/finance/v1/journals/', data);

// Get invoices
const invoices = await ApiClient.get('/finance/v1/invoices/');

// Post receipt
await ApiClient.post(`/finance/v1/receipts/${id}/post_receipt/`);
```






import pytest
from finance.models import Journal, JournalLine

@pytest.mark.django_db
def test_journal_creation():
    journal = Journal.objects.create(description="Test Journal")
    assert journal.description == "Test Journal"

@pytest.mark.django_db
def test_journal_line_constraints():
    journal = Journal.objects.create(description="Test Journal")
    line = JournalLine.objects.create(
        journal=journal,
        account="Test Account",
        debit=100.00,
        credit=0.00
    )
    assert line.debit == 100.00
    assert line.credit == 0.00

# Add more unit tests for domain rules like period close locks, installment schedules, commission accrual

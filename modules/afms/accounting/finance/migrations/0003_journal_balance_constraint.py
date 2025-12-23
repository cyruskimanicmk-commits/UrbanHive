from django.db import migrations


class Migration(migrations.Migration):
    """
    Enforce balanced journals at the database level using a PostgreSQL trigger.
    This raises an exception if the sum of debit amounts differs from credit
    amounts for a journal beyond a small tolerance.
    """

    dependencies = [
        ("finance", "0002_journal_line_constraints"),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
            -- Create or replace the balance check function
            CREATE OR REPLACE FUNCTION finance_check_journal_balance() RETURNS trigger AS $$
            DECLARE
                total_debit NUMERIC(19,4);
                total_credit NUMERIC(19,4);
                diff NUMERIC(19,4);
            BEGIN
                SELECT COALESCE(SUM(debit_amount),0), COALESCE(SUM(credit_amount),0)
                  INTO total_debit, total_credit
                  FROM finance_journal_line
                 WHERE journal_id = NEW.journal_id;

                diff := ABS(total_debit - total_credit);
                IF diff > 0.01 THEN
                    RAISE EXCEPTION 'Unbalanced journal %: debit %, credit %, diff %', NEW.journal_id, total_debit, total_credit, diff;
                END IF;
                RETURN NEW;
            END;
            $$ LANGUAGE plpgsql;

            -- Drop existing trigger if any to allow recreation
            DROP TRIGGER IF EXISTS finance_journal_line_balance_check ON finance_journal_line;

            -- Trigger on insert/update/delete of lines
            CREATE TRIGGER finance_journal_line_balance_check
            AFTER INSERT OR UPDATE OR DELETE ON finance_journal_line
            FOR EACH ROW EXECUTE FUNCTION finance_check_journal_balance();
            """,
            reverse_sql="""
            DROP TRIGGER IF EXISTS finance_journal_line_balance_check ON finance_journal_line;
            DROP FUNCTION IF EXISTS finance_check_journal_balance();
            """,
        ),
    ]

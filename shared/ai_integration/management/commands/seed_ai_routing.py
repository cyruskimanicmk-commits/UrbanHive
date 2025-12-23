from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from shared.ai_integration.models import RoutingPolicy, PromptTemplate, AIProvider


class Command(BaseCommand):
    help = "Seed routing policies and prompt templates for AI workflows"

    def handle(self, *args, **options):
        User = get_user_model()
        admin = User.objects.filter(is_superuser=True).first()

        policies = [
            dict(
                name="Lead Summary (Sales)",
                task_type="lead_summary",
                data_classification="internal",
                primary_provider=AIProvider.ANTHROPIC,
                primary_model="claude-3-sonnet-20240229",
                max_tokens=4000,
                max_cost=0.2,
                max_latency_ms=8000,
                policy_tags=["sales", "summary"],
            ),
            dict(
                name="Expense Classification (Finance)",
                task_type="expense_classification",
                data_classification="financial",
                primary_provider=AIProvider.OPENAI,
                primary_model="gpt-4o-mini",
                backup_provider=AIProvider.OPENAI,
                backup_model="gpt-3.5-turbo",
                max_tokens=2000,
                max_cost=0.15,
                max_latency_ms=6000,
                policy_tags=["finance", "structured"],
            ),
            dict(
                name="Doc Drafting (Ops)",
                task_type="doc_draft",
                data_classification="internal",
                primary_provider=AIProvider.MICROSOFT,
                primary_model="gpt-4",
                max_tokens=3500,
                max_cost=0.25,
                max_latency_ms=10000,
                policy_tags=["ops", "docs"],
            ),
        ]

        for data in policies:
            RoutingPolicy.objects.update_or_create(
                name=data["name"],
                defaults={**data, "created_by": admin},
            )

        templates = [
            dict(
                name="Lead Summary v1",
                version="v1",
                system_prompt="You are a sales assistant summarizing leads with next-best-actions.",
                template=(
                    "Summarize the lead in bullet points, then propose 3 next best actions.\n"
                    "Lead data:\n{lead_data}\n"
                    "Output JSON with keys: summary, risk_flags, next_best_actions."
                ),
                purpose="Lead summarization",
                audience="Sales",
                task_type="lead_summary",
                required_fields=["lead_data"],
                metadata={"output_format": "json"},
            ),
            dict(
                name="Expense Classification v1",
                version="v1",
                system_prompt="You are a finance assistant classifying expenses into chart-of-accounts.",
                template=(
                    "Classify each expense into ledger account and tax code.\n"
                    "Expenses:\n{expenses}\n"
                    "Output JSON list with fields: description, amount, suggested_account, tax_code, confidence."
                ),
                purpose="Expense classification",
                audience="Finance",
                task_type="expense_classification",
                required_fields=["expenses"],
                metadata={"output_format": "json"},
            ),
            dict(
                name="Ops Doc Draft v1",
                version="v1",
                system_prompt="You draft internal ops documents concisely with checklists.",
                template=(
                    "Draft the document based on:\n"
                    "Context: {context}\n"
                    "Constraints: {constraints}\n"
                    "Produce sections: overview, steps, approvals, risks."
                ),
                purpose="Ops document drafting",
                audience="Operations",
                task_type="doc_draft",
                required_fields=["context", "constraints"],
                metadata={"output_format": "markdown"},
            ),
        ]

        for data in templates:
            PromptTemplate.objects.update_or_create(
                name=data["name"],
                version=data["version"],
                defaults={**data, "created_by": admin},
            )

        self.stdout.write(self.style.SUCCESS("Seeded routing policies and prompt templates."))

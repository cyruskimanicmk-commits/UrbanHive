"""
Django management command to create a sample API_Contracts.xlsx template.
"""
from django.core.management.base import BaseCommand
from pathlib import Path
from api_validation.utils import create_sample_excel_template


class Command(BaseCommand):
    help = "Create a sample API_Contracts.xlsx template file"
    
    def add_arguments(self, parser):
        parser.add_argument(
            "--output",
            type=str,
            default="API_Contracts_Template.xlsx",
            help="Output filename (default: API_Contracts_Template.xlsx)",
        )
    
    def handle(self, *args, **options):
        output_file = options.get("output")
        
        try:
            file_path = create_sample_excel_template(output_file)
            self.stdout.write(
                self.style.SUCCESS(f"✓ Created template file: {file_path}")
            )
            self.stdout.write(
                "\nFill in the template with your API contracts and save as API_Contracts.xlsx"
            )
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"✗ Failed to create template: {str(e)}"))
            raise


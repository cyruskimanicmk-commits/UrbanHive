"""
Django management command to validate API responses against JSON schemas from API_Contracts.xlsx.
"""
import os
import json
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from pathlib import Path
import logging

from api_validation.contract_reader import ContractReader
from api_validation.schema_validator import SchemaValidator
from api_validation.api_client import APIClient

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = """
    Validate API responses against JSON schemas defined in API_Contracts.xlsx.
    
    Usage:
        python manage.py validate_api_contracts
        python manage.py validate_api_contracts --excel path/to/API_Contracts.xlsx
        python manage.py validate_api_contracts --base-url http://localhost:8000
        python manage.py validate_api_contracts --auth-email admin@example.com
        python manage.py validate_api_contracts --endpoint "/api/leads/" --method GET
    """
    
    def add_arguments(self, parser):
        parser.add_argument(
            "--excel",
            type=str,
            default=None,
            help="Path to API_Contracts.xlsx file (default: API_Contracts.xlsx in project root)",
        )
        
        parser.add_argument(
            "--base-url",
            type=str,
            default="http://localhost:8000",
            help="Base URL for API (default: http://localhost:8000)",
        )
        
        parser.add_argument(
            "--auth-email",
            type=str,
            default=None,
            help="Email of user to authenticate with (uses first staff user if not provided)",
        )
        
        parser.add_argument(
            "--auth-password",
            type=str,
            default=None,
            help="Password for authentication (optional)",
        )
        
        parser.add_argument(
            "--endpoint",
            type=str,
            default=None,
            help="Validate specific endpoint only",
        )
        
        parser.add_argument(
            "--method",
            type=str,
            default=None,
            help="HTTP method for specific endpoint (requires --endpoint)",
        )
        
        parser.add_argument(
            "--output",
            type=str,
            default=None,
            help="Output file for validation report (JSON format)",
        )
        
        parser.add_argument(
            "--verbose",
            action="store_true",
            help="Show detailed validation errors",
        )
    
    def handle(self, *args, **options):
        """Execute the command."""
        excel_file = options.get("excel")
        base_url = options.get("base_url")
        auth_email = options.get("auth_email")
        auth_password = options.get("auth_password")
        endpoint_filter = options.get("endpoint")
        method_filter = options.get("method")
        output_file = options.get("output")
        verbose = options.get("verbose")
        
        self.stdout.write(self.style.SUCCESS("Starting API Contract Validation..."))
        self.stdout.write("=" * 70)
        
        # Initialize components
        try:
            reader = ContractReader(excel_file_path=excel_file)
            validator = SchemaValidator()
            client = APIClient(base_url=base_url)
            
            # Authenticate if needed
            if auth_email or not endpoint_filter:  # Auto-auth for bulk validation
                self.stdout.write("Authenticating API client...")
                client.get_token_for_user(auth_email, auth_password)
        except Exception as e:
            raise CommandError(f"Failed to initialize validator: {str(e)}")
        
        # Read contracts
        try:
            if endpoint_filter:
                if method_filter:
                    contracts = reader.get_contracts_by_endpoint(endpoint_filter, method_filter)
                else:
                    contracts = reader.get_contracts_by_endpoint(endpoint_filter)
                
                if not contracts:
                    self.stdout.write(
                        self.style.WARNING(
                            f"No contracts found for endpoint: {endpoint_filter}"
                        )
                    )
                    return
            else:
                contracts = reader.read_contracts()
            
            self.stdout.write(f"Found {len(contracts)} contract(s) to validate\n")
        except Exception as e:
            raise CommandError(f"Failed to read contracts: {str(e)}")
        
        # Validate each contract
        results = []
        passed = 0
        failed = 0
        skipped = 0
        
        for contract in contracts:
            result = self._validate_contract(
                contract, client, validator, verbose
            )
            results.append(result)
            
            if result["status"] == "passed":
                passed += 1
            elif result["status"] == "failed":
                failed += 1
            else:
                skipped += 1
        
        # Print summary
        self.stdout.write("\n" + "=" * 70)
        self.stdout.write(self.style.SUCCESS("Validation Summary"))
        self.stdout.write("=" * 70)
        self.stdout.write(f"Total Contracts: {len(contracts)}")
        self.stdout.write(self.style.SUCCESS(f"✓ Passed: {passed}"))
        self.stdout.write(self.style.ERROR(f"✗ Failed: {failed}"))
        self.stdout.write(self.style.WARNING(f"- Skipped: {skipped}"))
        
        # Print detailed results
        if verbose or failed > 0:
            self.stdout.write("\n" + "=" * 70)
            self.stdout.write("Detailed Results")
            self.stdout.write("=" * 70)
            
            for result in results:
                self._print_result(result, verbose)
        
        # Save to file if requested
        if output_file:
            self._save_results(results, output_file)
            self.stdout.write(f"\nResults saved to: {output_file}")
        
        # Exit with error code if any failures
        if failed > 0:
            raise CommandError(f"Validation failed: {failed} contract(s) failed validation")
    
    def _validate_contract(
        self,
        contract: Dict,
        client: APIClient,
        validator: SchemaValidator,
        verbose: bool
    ) -> Dict:
        """Validate a single contract."""
        endpoint = contract.get("endpoint", "").strip()
        method = contract.get("method", "GET").strip().upper()
        expected_status = contract.get("status_code")
        request_body = contract.get("body") or contract.get("request_body")
        request_headers = contract.get("headers")
        description = contract.get("description", "")
        
        result = {
            "endpoint": endpoint,
            "method": method,
            "expected_status": expected_status,
            "description": description,
            "status": "skipped",
            "errors": [],
            "response_data": None,
            "response_status": None,
        }
        
        # Make API request
        try:
            response_info = client.test_endpoint(
                endpoint=endpoint,
                method=method,
                request_body=request_body,
                headers=request_headers
            )
            
            result["response_status"] = response_info["status_code"]
            result["response_data"] = response_info["response_data"]
            
            # Validate response
            is_valid, errors = validator.validate_response(
                response_data=response_info["response_data"],
                contract=contract,
                response_status_code=response_info["status_code"]
            )
            
            if is_valid:
                result["status"] = "passed"
            else:
                result["status"] = "failed"
                result["errors"] = errors
        
        except Exception as e:
            result["status"] = "failed"
            result["errors"] = [f"Request failed: {str(e)}"]
            logger.error(f"Error validating {endpoint}: {str(e)}", exc_info=True)
        
        return result
    
    def _print_result(self, result: Dict, verbose: bool):
        """Print validation result."""
        endpoint = result["endpoint"]
        method = result["method"]
        status = result["status"]
        expected_status = result.get("expected_status")
        actual_status = result.get("response_status")
        
        if status == "passed":
            status_icon = self.style.SUCCESS("✓")
            status_text = "PASSED"
        elif status == "failed":
            status_icon = self.style.ERROR("✗")
            status_text = "FAILED"
        else:
            status_icon = self.style.WARNING("-")
            status_text = "SKIPPED"
        
        self.stdout.write(f"\n{status_icon} [{method}] {endpoint} - {status_text}")
        
        if expected_status and actual_status:
            if expected_status != actual_status:
                self.stdout.write(
                    self.style.WARNING(
                        f"  Status Code: Expected {expected_status}, Got {actual_status}"
                    )
                )
            else:
                self.stdout.write(f"  Status Code: {actual_status} ✓")
        
        if result.get("description"):
            self.stdout.write(f"  Description: {result['description']}")
        
        if status == "failed" and result.get("errors"):
            self.stdout.write(self.style.ERROR("  Errors:"))
            for error in result["errors"]:
                self.stdout.write(self.style.ERROR(f"    - {error}"))
        
        if verbose and result.get("response_data"):
            self.stdout.write(f"  Response: {json.dumps(result['response_data'], indent=2)[:200]}...")
    
    def _save_results(self, results: List[Dict], output_file: str):
        """Save validation results to JSON file."""
        output_path = Path(output_file)
        
        # Create directory if needed
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Prepare summary
        summary = {
            "total": len(results),
            "passed": sum(1 for r in results if r["status"] == "passed"),
            "failed": sum(1 for r in results if r["status"] == "failed"),
            "skipped": sum(1 for r in results if r["status"] == "skipped"),
            "results": results,
        }
        
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)


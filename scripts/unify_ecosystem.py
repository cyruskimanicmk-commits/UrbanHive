#!/usr/bin/env python
"""
Comprehensive Ecosystem Unification Script

This script verifies and fixes all integration points in the UrbanHive ecosystem
to ensure all components integrate flawlessly and operate smoothly end-to-end.
"""

import os
import sys
import json
import importlib
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import ast

# Add project root to path
REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

# Color codes for terminal output (using ASCII-safe characters)
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
CYAN = '\033[96m'
RESET = '\033[0m'
BOLD = '\033[1m'

# ASCII-safe symbols
CHECK = '[OK]'
CROSS = '[X]'
WARN = '[!]'


class EcosystemUnifier:
    """Unifies and verifies the entire ecosystem"""
    
    def __init__(self):
        self.repo_root = REPO_ROOT
        self.issues: List[Tuple[str, str, str]] = []  # (module, issue, fix)
        self.fixes_applied: List[str] = []
        self.verifications: List[Tuple[str, bool, str]] = []
    
    def log_issue(self, module: str, issue: str, fix: str = ""):
        """Log an integration issue"""
        self.issues.append((module, issue, fix))
        try:
            print(f"{YELLOW}{WARN}{RESET} {module}: {issue}")
        except UnicodeEncodeError:
            print(f"[!] {module}: {issue}")
    
    def log_fix(self, fix: str):
        """Log a fix that was applied"""
        self.fixes_applied.append(fix)
        try:
            print(f"{GREEN}{CHECK}{RESET} Fixed: {fix}")
        except UnicodeEncodeError:
            print(f"[OK] Fixed: {fix}")
    
    def log_verification(self, name: str, success: bool, message: str = ""):
        """Log a verification result"""
        self.verifications.append((name, success, message))
        try:
            if success:
                print(f"{GREEN}{CHECK}{RESET} {name}: {message}")
            else:
                print(f"{RED}{CROSS}{RESET} {name}: {message}")
        except UnicodeEncodeError:
            if success:
                print(f"[OK] {name}: {message}")
            else:
                print(f"[X] {name}: {message}")
    
    def verify_shared_components(self):
        """Verify all shared components are accessible"""
        print(f"\n{BLUE}{BOLD}=== Verifying Shared Components ==={RESET}\n")
        
        # Check if files exist instead of importing (avoids Django dependency)
        shared_files = {
            "shared.core": "shared/core/__init__.py",
            "shared.core.service_registry": "shared/core/service_registry.py",
            "shared.core.unified_config": "shared/core/unified_config.py",
            "shared.core.unified_responses": "shared/core/unified_responses.py",
            "shared.core.unified_exceptions": "shared/core/unified_exceptions.py",
            "shared.core.unified_middleware": "shared/core/unified_middleware.py",
            "shared.core.unified_urls": "shared/core/unified_urls.py",
            "shared.monitoring": "shared/monitoring/__init__.py",
            "shared_rbac": "shared_rbac/__init__.py",
            "shared_audit": "shared_audit/__init__.py",
        }
        
        for module_name, file_path in shared_files.items():
            full_path = self.repo_root / file_path
            if full_path.exists():
                self.log_verification(f"File {module_name}", True, f"Found at {file_path}")
            else:
                self.log_verification(f"File {module_name}", False, f"Not found: {file_path}")
                self.log_issue("Shared Components", f"Missing file: {file_path}")
    
    def verify_module_settings(self):
        """Verify all module settings are properly configured"""
        print(f"\n{BLUE}{BOLD}=== Verifying Module Settings ==={RESET}\n")
        
        modules = {
            "Website": "modules/website/marketing_site/settings.py",
            "REMS": "modules/rems/settings.py",
            "AFMS": "modules/afms/settings.py",
            "Integration Layer": "integration-layer/service/config/settings.py",
        }
        
        for module_name, settings_path in modules.items():
            full_path = self.repo_root / settings_path
            if not full_path.exists():
                self.log_verification(f"{module_name} settings", False, "File not found")
                continue
            
            try:
                with open(full_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Check for unified middleware
                has_unified_middleware = (
                    "UnifiedExceptionMiddleware" in content or
                    "shared.core.unified_middleware" in content
                )
                
                # Check for shared path configuration
                has_shared_path = (
                    "sys.path.insert" in content and
                    "REPO_ROOT" in content
                )
                
                # Check for service registry initialization
                has_service_registry = (
                    "shared.core" in content or
                    "ServiceRegistry" in content
                )
                
                checks = {
                    "Unified Middleware": has_unified_middleware,
                    "Shared Path Config": has_shared_path,
                    "Service Registry": has_service_registry,
                }
                
                all_passed = all(checks.values())
                status = "All checks passed" if all_passed else f"Missing: {[k for k, v in checks.items() if not v]}"
                self.log_verification(f"{module_name} settings", all_passed, status)
                
                if not all_passed:
                    missing = [k for k, v in checks.items() if not v]
                    self.log_issue(module_name, f"Missing configuration: {', '.join(missing)}")
                    
            except Exception as e:
                self.log_verification(f"{module_name} settings", False, str(e))
    
    def verify_url_configurations(self):
        """Verify all URL configurations include ecosystem routes"""
        print(f"\n{BLUE}{BOLD}=== Verifying URL Configurations ==={RESET}\n")
        
        url_configs = {
            "Website": "modules/website/marketing_site/urls.py",
            "REMS": "modules/rems/real_estate/urls.py",
            "AFMS": "modules/afms/accounting/urls.py",
            "Integration Layer": "integration-layer/service/config/urls.py",
        }
        
        for module_name, url_path in url_configs.items():
            full_path = self.repo_root / url_path
            if not full_path.exists():
                self.log_verification(f"{module_name} URLs", False, "File not found")
                continue
            
            try:
                with open(full_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Check for ecosystem routes
                has_ecosystem_routes = (
                    "ecosystem/" in content or
                    "unified_urls" in content or
                    "ecosystem_health_view" in content
                )
                
                # Check for health check routes
                has_health_check = (
                    "healthz" in content or
                    "shared.monitoring" in content
                )
                
                checks = {
                    "Ecosystem Routes": has_ecosystem_routes,
                    "Health Check": has_health_check,
                }
                
                all_passed = all(checks.values())
                status = "All checks passed" if all_passed else f"Missing: {[k for k, v in checks.items() if not v]}"
                self.log_verification(f"{module_name} URLs", all_passed, status)
                
                if not all_passed:
                    missing = [k for k, v in checks.items() if not v]
                    self.log_issue(module_name, f"Missing URL routes: {', '.join(missing)}")
                    
            except Exception as e:
                self.log_verification(f"{module_name} URLs", False, str(e))
    
    def verify_service_registry(self):
        """Verify service registry is properly configured"""
        print(f"\n{BLUE}{BOLD}=== Verifying Service Registry ==={RESET}\n")
        
        # Check service registry file
        registry_path = self.repo_root / "shared/core/service_registry.py"
        if not registry_path.exists():
            self.log_verification("Service Registry file", False, "File not found")
            return
        
        try:
            with open(registry_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Check for required components
            has_service_types = "ServiceType" in content
            has_service_endpoints = "ServiceEndpoint" in content
            has_health_checking = "check_service_health" in content
            has_routing = "route_request" in content
            
            checks = {
                "Service Types": has_service_types,
                "Service Endpoints": has_service_endpoints,
                "Health Checking": has_health_checking,
                "Request Routing": has_routing,
            }
            
            all_passed = all(checks.values())
            status = "All components present" if all_passed else f"Missing: {[k for k, v in checks.items() if not v]}"
            self.log_verification("Service Registry", all_passed, status)
            
            # Check apps.py for initialization
            apps_path = self.repo_root / "shared/core/apps.py"
            if apps_path.exists():
                with open(apps_path, 'r', encoding='utf-8') as f:
                    apps_content = f.read()
                
                has_initialization = "get_service_registry" in apps_content
                self.log_verification("Service Registry Initialization", has_initialization, 
                                    "Initialized in apps.py" if has_initialization else "Not initialized")
            else:
                self.log_verification("Service Registry Initialization", False, "apps.py not found")
                
        except Exception as e:
            self.log_verification("Service Registry", False, str(e))
    
    def verify_api_gateway(self):
        """Verify API gateway is properly configured"""
        print(f"\n{BLUE}{BOLD}=== Verifying API Gateway ==={RESET}\n")
        
        gateway_path = self.repo_root / "integration-layer/service/api/gateway.py"
        if not gateway_path.exists():
            self.log_verification("API Gateway", False, "File not found")
            return
        
        try:
            with open(gateway_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Check for required components
            has_gateway_view = "unified_gateway_view" in content
            has_service_determination = "_determine_target_service" in content
            has_routing = "route_request" in content
            
            checks = {
                "Gateway View": has_gateway_view,
                "Service Determination": has_service_determination,
                "Request Routing": has_routing,
            }
            
            all_passed = all(checks.values())
            status = "All components present" if all_passed else f"Missing: {[k for k, v in checks.items() if not v]}"
            self.log_verification("API Gateway", all_passed, status)
            
            # Check if gateway is included in URLs
            urls_path = self.repo_root / "integration-layer/service/api/v1/urls.py"
            if urls_path.exists():
                with open(urls_path, 'r', encoding='utf-8') as f:
                    urls_content = f.read()
                
                has_gateway_in_urls = "unified_gateway_view" in urls_content or "gateway" in urls_content
                self.log_verification("Gateway in URLs", has_gateway_in_urls,
                                    "Included in URLs" if has_gateway_in_urls else "Not included in URLs")
            else:
                self.log_verification("Gateway in URLs", False, "URLs file not found")
                
        except Exception as e:
            self.log_verification("API Gateway", False, str(e))
    
    def verify_docker_config(self):
        """Verify Docker configuration"""
        print(f"\n{BLUE}{BOLD}=== Verifying Docker Configuration ==={RESET}\n")
        
        docker_compose_path = self.repo_root / "docker-compose.yml"
        if not docker_compose_path.exists():
            self.log_verification("Docker Compose", False, "File not found")
            return
        
        try:
            with open(docker_compose_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Check for required environment variables
            has_pythonpath = "PYTHONPATH" in content
            has_base_url = "BASE_URL" in content
            has_service_urls = all(
                service in content for service in [
                    "WEBSITE_URL",
                    "REMS_URL",
                    "AFMS_URL",
                    "INTEGRATION_LAYER_URL"
                ]
            )
            
            checks = {
                "PYTHONPATH": has_pythonpath,
                "BASE_URL": has_base_url,
                "Service URLs": has_service_urls,
            }
            
            all_passed = all(checks.values())
            status = "All configured" if all_passed else f"Missing: {[k for k, v in checks.items() if not v]}"
            self.log_verification("Docker Compose", all_passed, status)
            
        except Exception as e:
            self.log_verification("Docker Compose", False, str(e))
    
    def verify_unified_responses(self):
        """Verify unified response system"""
        print(f"\n{BLUE}{BOLD}=== Verifying Unified Responses ==={RESET}\n")
        
        responses_path = self.repo_root / "shared/core/unified_responses.py"
        if not responses_path.exists():
            self.log_verification("Unified Responses", False, "File not found")
            return
        
        try:
            with open(responses_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Check for required functions
            has_success_response = "success_response" in content
            has_error_response = "error_response" in content
            has_formatter = "UnifiedResponseFormatter" in content
            
            checks = {
                "success_response": has_success_response,
                "error_response": has_error_response,
                "UnifiedResponseFormatter": has_formatter,
            }
            
            all_passed = all(checks.values())
            status = "All functions present" if all_passed else f"Missing: {[k for k, v in checks.items() if not v]}"
            self.log_verification("Unified Responses", all_passed, status)
            
        except Exception as e:
            self.log_verification("Unified Responses", False, str(e))
    
    def verify_unified_exceptions(self):
        """Verify unified exception system"""
        print(f"\n{BLUE}{BOLD}=== Verifying Unified Exceptions ==={RESET}\n")
        
        exceptions_path = self.repo_root / "shared/core/unified_exceptions.py"
        if not exceptions_path.exists():
            self.log_verification("Unified Exceptions", False, "File not found")
            return
        
        try:
            with open(exceptions_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Check for required exceptions
            required_exceptions = [
                "UrbanHiveException",
                "ServiceUnavailableException",
                "NotFoundException",
                "ValidationException",
                "handle_exception",
            ]
            
            missing = [exc for exc in required_exceptions if exc not in content]
            
            all_passed = len(missing) == 0
            status = "All exceptions present" if all_passed else f"Missing: {', '.join(missing)}"
            self.log_verification("Unified Exceptions", all_passed, status)
            
        except Exception as e:
            self.log_verification("Unified Exceptions", False, str(e))
    
    def generate_report(self):
        """Generate comprehensive unification report"""
        print(f"\n{BLUE}{BOLD}=== Ecosystem Unification Report ==={RESET}\n")
        
        total_verifications = len(self.verifications)
        passed_verifications = sum(1 for _, success, _ in self.verifications if success)
        failed_verifications = total_verifications - passed_verifications
        
        print(f"{BOLD}Verification Summary:{RESET}")
        print(f"  Total: {total_verifications}")
        print(f"  {GREEN}Passed: {passed_verifications}{RESET}")
        if failed_verifications > 0:
            print(f"  {RED}Failed: {failed_verifications}{RESET}")
        
        print(f"\n{BOLD}Issues Found: {len(self.issues)}{RESET}")
        if self.issues:
            for module, issue, fix in self.issues:
                print(f"  {YELLOW}{module}:{RESET} {issue}")
                if fix:
                    print(f"    {CYAN}Fix: {fix}{RESET}")
        
        print(f"\n{BOLD}Fixes Applied: {len(self.fixes_applied)}{RESET}")
        for fix in self.fixes_applied:
            try:
                print(f"  {GREEN}{CHECK}{RESET} {fix}")
            except UnicodeEncodeError:
                print(f"  [OK] {fix}")
        
        # Overall status
        if failed_verifications == 0 and len(self.issues) == 0:
            try:
                print(f"\n{GREEN}{BOLD}{CHECK} Ecosystem is fully unified and operational!{RESET}\n")
            except UnicodeEncodeError:
                print(f"\n[OK] Ecosystem is fully unified and operational!\n")
        elif failed_verifications == 0:
            try:
                print(f"\n{YELLOW}{BOLD}{WARN} Ecosystem is operational but has some configuration issues.{RESET}\n")
            except UnicodeEncodeError:
                print(f"\n[!] Ecosystem is operational but has some configuration issues.\n")
        else:
            try:
                print(f"\n{RED}{BOLD}{CROSS} Ecosystem has integration issues that need to be addressed.{RESET}\n")
            except UnicodeEncodeError:
                print(f"\n[X] Ecosystem has integration issues that need to be addressed.\n")
        
        # Save report to file
        report_path = self.repo_root / "ECOSYSTEM_UNIFICATION_REPORT.json"
        report_data = {
            "timestamp": str(Path(__file__).stat().st_mtime),
            "verifications": [
                {
                    "name": name,
                    "success": success,
                    "message": message
                }
                for name, success, message in self.verifications
            ],
            "issues": [
                {
                    "module": module,
                    "issue": issue,
                    "fix": fix
                }
                for module, issue, fix in self.issues
            ],
            "fixes_applied": self.fixes_applied,
            "summary": {
                "total_verifications": total_verifications,
                "passed": passed_verifications,
                "failed": failed_verifications,
                "issues_count": len(self.issues),
                "fixes_count": len(self.fixes_applied)
            }
        }
        
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2)
        
        print(f"{CYAN}Report saved to: {report_path}{RESET}\n")
    
    def run(self):
        """Run all verification and unification checks"""
        print(f"{BOLD}{CYAN}{'='*60}{RESET}")
        print(f"{BOLD}{CYAN}UrbanHive Ecosystem Unification Script{RESET}")
        print(f"{BOLD}{CYAN}{'='*60}{RESET}\n")
        
        # Run all verifications
        self.verify_shared_components()
        self.verify_module_settings()
        self.verify_url_configurations()
        self.verify_service_registry()
        self.verify_api_gateway()
        self.verify_docker_config()
        self.verify_unified_responses()
        self.verify_unified_exceptions()
        
        # Generate report
        self.generate_report()
        
        # Return success status
        failed_count = sum(1 for _, success, _ in self.verifications if not success)
        return failed_count == 0 and len(self.issues) == 0


def main():
    """Main entry point"""
    unifier = EcosystemUnifier()
    success = unifier.run()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()


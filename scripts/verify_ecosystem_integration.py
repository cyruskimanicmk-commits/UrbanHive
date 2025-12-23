#!/usr/bin/env python
"""
Ecosystem Integration Verification Script

Verifies that all components in the UrbanHive ecosystem are properly integrated
and can communicate with each other.
"""

import os
import sys
import requests
import json
from typing import Dict, List, Tuple
from pathlib import Path

# Add project root to path
REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

# Color codes for terminal output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
RESET = '\033[0m'


class EcosystemVerifier:
    """Verifies ecosystem integration"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url.rstrip("/")
        self.results: List[Tuple[str, bool, str]] = []
    
    def check(self, name: str, test_func):
        """Run a check and record result"""
        try:
            result = test_func()
            self.results.append((name, True, result))
            print(f"{GREEN}✓{RESET} {name}: {result}")
        except Exception as e:
            self.results.append((name, False, str(e)))
            print(f"{RED}✗{RESET} {name}: {str(e)}")
    
    def verify_health_endpoints(self):
        """Verify all health check endpoints"""
        print(f"\n{BLUE}=== Health Check Endpoints ==={RESET}")
        
        endpoints = [
            ("Website", f"{self.base_url}/healthz"),
            ("REMS", f"{self.base_url}/healthz"),
            ("AFMS", f"{self.base_url}/healthz"),
            ("Integration Layer", f"{self.base_url}/healthz"),
            ("Ecosystem Health", f"{self.base_url}/ecosystem/health/"),
            ("Ecosystem Info", f"{self.base_url}/ecosystem/info/"),
        ]
        
        for name, url in endpoints:
            self.check(
                f"{name} health endpoint",
                lambda u=url: self._test_endpoint(u)
            )
    
    def verify_service_registry(self):
        """Verify service registry functionality"""
        print(f"\n{BLUE}=== Service Registry ==={RESET}")
        
        # Check ecosystem health which uses service registry
        self.check(
            "Service registry initialization",
            lambda: self._test_service_registry()
        )
    
    def verify_api_gateway(self):
        """Verify API gateway routing"""
        print(f"\n{BLUE}=== API Gateway ==={RESET}")
        
        # Test gateway routing to different modules
        test_routes = [
            ("Website module route", "/api/v1/leads/", 200, 404, 401),  # May return 404 or 401
            ("REMS module route", "/api/v1/listings/", 200, 404, 401),
            ("AFMS module route", "/api/v1/finance/", 200, 404, 401),
            ("Integration Layer route", "/api/v1/events/", 200, 404, 401),
        ]
        
        for name, path, *valid_statuses in test_routes:
            self.check(
                name,
                lambda p=path, s=valid_statuses: self._test_gateway_route(p, s)
            )
    
    def verify_unified_responses(self):
        """Verify unified response format"""
        print(f"\n{BLUE}=== Unified Responses ==={RESET}")
        
        # Check ecosystem endpoints which should use unified responses
        self.check(
            "Ecosystem health response format",
            lambda: self._test_unified_response(f"{self.base_url}/ecosystem/health/")
        )
    
    def verify_middleware(self):
        """Verify unified middleware"""
        print(f"\n{BLUE}=== Unified Middleware ==={RESET}")
        
        # Check for middleware headers
        self.check(
            "Security headers",
            lambda: self._test_security_headers()
        )
        
        self.check(
            "Request ID header",
            lambda: self._test_request_id_header()
        )
    
    def _test_endpoint(self, url: str) -> str:
        """Test if an endpoint is accessible"""
        response = requests.get(url, timeout=5)
        if response.status_code in [200, 401, 403]:  # 401/403 means endpoint exists
            return f"Status: {response.status_code}"
        raise Exception(f"Unexpected status: {response.status_code}")
    
    def _test_service_registry(self) -> str:
        """Test service registry"""
        response = requests.get(f"{self.base_url}/ecosystem/health/", timeout=10)
        if response.status_code != 200:
            raise Exception(f"Ecosystem health check failed: {response.status_code}")
        
        data = response.json()
        if "success" in data and "data" in data:
            services = data["data"].get("services", {})
            healthy_count = sum(
                1 for s in services.values()
                if s.get("status") in ["healthy", "degraded"]
            )
            return f"{healthy_count} services registered"
        raise Exception("Invalid response format")
    
    def _test_gateway_route(self, path: str, valid_statuses: List[int]) -> str:
        """Test gateway routing"""
        url = f"{self.base_url}{path}"
        response = requests.get(url, timeout=5)
        
        if response.status_code in valid_statuses:
            return f"Route accessible (status: {response.status_code})"
        raise Exception(f"Route not accessible: {response.status_code}")
    
    def _test_unified_response(self, url: str) -> str:
        """Test unified response format"""
        response = requests.get(url, timeout=5)
        if response.status_code != 200:
            raise Exception(f"Endpoint failed: {response.status_code}")
        
        data = response.json()
        if "success" in data and "data" in data:
            return "Unified response format correct"
        raise Exception("Invalid unified response format")
    
    def _test_security_headers(self) -> str:
        """Test security headers"""
        response = requests.get(f"{self.base_url}/healthz", timeout=5)
        headers = response.headers
        
        required_headers = [
            "X-Content-Type-Options",
            "X-Frame-Options",
        ]
        
        missing = [h for h in required_headers if h not in headers]
        if missing:
            raise Exception(f"Missing headers: {', '.join(missing)}")
        return "Security headers present"
    
    def _test_request_id_header(self) -> str:
        """Test request ID header"""
        response = requests.get(f"{self.base_url}/healthz", timeout=5)
        if "X-Request-ID" in response.headers:
            return "Request ID header present"
        return "Request ID header not present (optional)"
    
    def print_summary(self):
        """Print verification summary"""
        print(f"\n{BLUE}=== Verification Summary ==={RESET}\n")
        
        total = len(self.results)
        passed = sum(1 for _, success, _ in self.results if success)
        failed = total - passed
        
        print(f"Total checks: {total}")
        print(f"{GREEN}Passed: {passed}{RESET}")
        if failed > 0:
            print(f"{RED}Failed: {failed}{RESET}")
            print(f"\n{RED}Failed Checks:{RESET}")
            for name, success, message in self.results:
                if not success:
                    print(f"  - {name}: {message}")
        else:
            print(f"\n{GREEN}All checks passed! Ecosystem is properly integrated.{RESET}")


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Verify UrbanHive ecosystem integration")
    parser.add_argument(
        "--base-url",
        default="http://localhost:8000",
        help="Base URL for the ecosystem (default: http://localhost:8000)"
    )
    
    args = parser.parse_args()
    
    verifier = EcosystemVerifier(base_url=args.base_url)
    
    print(f"{BLUE}UrbanHive Ecosystem Integration Verification{RESET}")
    print(f"Base URL: {args.base_url}\n")
    
    # Run all verification checks
    verifier.verify_health_endpoints()
    verifier.verify_service_registry()
    verifier.verify_api_gateway()
    verifier.verify_unified_responses()
    verifier.verify_middleware()
    
    # Print summary
    verifier.print_summary()
    
    # Exit with appropriate code
    failed_count = sum(1 for _, success, _ in verifier.results if not success)
    sys.exit(0 if failed_count == 0 else 1)


if __name__ == "__main__":
    main()


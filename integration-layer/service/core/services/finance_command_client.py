"""Client helper for forwarding finance commands to AFMS."""
from __future__ import annotations

import json
import logging
from typing import Dict, Optional

import requests
from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder

logger = logging.getLogger(__name__)


class FinanceCommandClient:
    """HTTP client for sending finance command payloads to AFMS."""

    DEFAULT_TIMEOUT = 15

    @staticmethod
    def _base_url() -> str:
        return getattr(settings, "FINANCE_API_BASE", "http://localhost:8000/finance/v1")

    @staticmethod
    def _headers(idempotency_key: Optional[str] = None) -> Dict[str, str]:
        headers: Dict[str, str] = {"Content-Type": "application/json"}
        token = getattr(settings, "FINANCE_SERVICE_TOKEN", "")
        if token:
            headers["Authorization"] = f"Bearer {token}"
        if idempotency_key:
            headers["X-Idempotency-Key"] = idempotency_key
        return headers

    @classmethod
    def send_command(cls, command_slug: str, payload: Dict, idempotency_key: Optional[str] = None) -> requests.Response:
        """Send a finance command payload to AFMS and return the raw response."""

        url = f"{cls._base_url().rstrip('/')}/commands/{command_slug.strip('/')}/"
        headers = cls._headers(idempotency_key=idempotency_key)
        body = json.dumps(payload, cls=DjangoJSONEncoder)
        logger.info("Forwarding finance command %s to %s", command_slug, url)
        response = requests.post(url, headers=headers, data=body, timeout=cls.DEFAULT_TIMEOUT)
        logger.info("Finance command %s responded with %s", command_slug, response.status_code)
        return response

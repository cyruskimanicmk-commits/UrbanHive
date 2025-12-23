"""
Unified Configuration Management for UrbanHive Ecosystem

Provides consistent configuration access across all modules.
"""

import os
from typing import Any, Dict, Optional, List
from dataclasses import dataclass
from pathlib import Path
import json
import yaml


@dataclass
class DatabaseConfig:
    """Database configuration"""
    name: str
    user: str
    password: str
    host: str
    port: int
    engine: str = "django.db.backends.postgresql"
    
    @property
    def connection_string(self) -> str:
        """Get database connection string"""
        return f"{self.engine}://{self.user}:{self.password}@{self.host}:{self.port}/{self.name}"


@dataclass
class RedisConfig:
    """Redis configuration"""
    host: str
    port: int
    db: int = 0
    password: Optional[str] = None
    
    @property
    def url(self) -> str:
        """Get Redis URL"""
        if self.password:
            return f"redis://:{self.password}@{self.host}:{self.port}/{self.db}"
        return f"redis://{self.host}:{self.port}/{self.db}"


@dataclass
class CeleryConfig:
    """Celery configuration"""
    broker_url: str
    result_backend: str
    task_serializer: str = "json"
    accept_content: List[str] = None
    result_serializer: str = "json"
    timezone: str = "UTC"
    enable_utc: bool = True
    
    def __post_init__(self):
        if self.accept_content is None:
            self.accept_content = ["json"]


@dataclass
class SecurityConfig:
    """Security configuration"""
    secret_key: str
    allowed_hosts: List[str]
    csrf_trusted_origins: List[str]
    cors_allowed_origins: List[str]
    debug: bool = False
    secure_ssl_redirect: bool = True
    secure_cookies: bool = True
    session_cookie_secure: bool = True


@dataclass
class LoggingConfig:
    """Logging configuration"""
    level: str = "INFO"
    format: str = "json"
    file_path: Optional[str] = None
    sentry_dsn: Optional[str] = None
    sentry_environment: Optional[str] = None
    sentry_traces_sample_rate: float = 0.1


class UnifiedConfig:
    """
    Unified configuration manager for UrbanHive ecosystem.
    
    Provides consistent access to configuration across all modules.
    """
    
    _instance: Optional['UnifiedConfig'] = None
    _config: Dict[str, Any] = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._load_config()
        self._initialized = True
    
    def _load_config(self):
        """Load configuration from environment and config files"""
        # Load from environment variables
        self._config = {
            "environment": os.getenv("DJANGO_ENV", "development"),
            "base_url": os.getenv("BASE_URL", "http://localhost:8000"),
            "secret_key": os.getenv("SECRET_KEY", ""),
            "debug": os.getenv("DEBUG", "False").lower() == "true",
        }
        
        # Load database configs
        self._config["databases"] = {
            "website": self._load_database_config("WEBSITE_DB_", "website_db"),
            "rems": self._load_database_config("REMS_DB_", "rems_db"),
            "afms": self._load_database_config("AFMS_DB_", "afms_db"),
            "integration": self._load_database_config("INTEGRATION_DB_", "integration_db"),
        }
        
        # Load Redis config
        self._config["redis"] = self._load_redis_config()
        
        # Load Celery config
        self._config["celery"] = self._load_celery_config()
        
        # Load security config
        self._config["security"] = self._load_security_config()
        
        # Load logging config
        self._config["logging"] = self._load_logging_config()
        
        # Load service URLs
        self._config["services"] = {
            "website_url": os.getenv("WEBSITE_URL", self._config["base_url"]),
            "rems_url": os.getenv("REMS_URL", self._config["base_url"]),
            "afms_url": os.getenv("AFMS_URL", self._config["base_url"]),
            "integration_layer_url": os.getenv("INTEGRATION_LAYER_URL", self._config["base_url"]),
        }
    
    def _load_database_config(self, prefix: str, default_name: str) -> DatabaseConfig:
        """Load database configuration"""
        return DatabaseConfig(
            name=os.getenv(f"{prefix}NAME", default_name),
            user=os.getenv(f"{prefix}USER", "postgres"),
            password=os.getenv(f"{prefix}PASSWORD", ""),
            host=os.getenv(f"{prefix}HOST", "localhost"),
            port=int(os.getenv(f"{prefix}PORT", "5432")),
        )
    
    def _load_redis_config(self) -> RedisConfig:
        """Load Redis configuration"""
        redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        
        # Parse Redis URL
        if redis_url.startswith("redis://"):
            parts = redis_url.replace("redis://", "").split("/")
            host_port = parts[0].split("@")[-1].split(":")
            host = host_port[0]
            port = int(host_port[1]) if len(host_port) > 1 else 6379
            db = int(parts[1]) if len(parts) > 1 else 0
            password = parts[0].split("@")[0] if "@" in parts[0] else None
        else:
            host = os.getenv("REDIS_HOST", "localhost")
            port = int(os.getenv("REDIS_PORT", "6379"))
            db = int(os.getenv("REDIS_DB", "0"))
            password = os.getenv("REDIS_PASSWORD")
        
        return RedisConfig(host=host, port=port, db=db, password=password)
    
    def _load_celery_config(self) -> CeleryConfig:
        """Load Celery configuration"""
        redis_config = self._config.get("redis", self._load_redis_config())
        
        return CeleryConfig(
            broker_url=os.getenv("CELERY_BROKER_URL", redis_config.url),
            result_backend=os.getenv("CELERY_RESULT_BACKEND", redis_config.url),
        )
    
    def _load_security_config(self) -> SecurityConfig:
        """Load security configuration"""
        allowed_hosts = os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
        csrf_origins = os.getenv("CSRF_TRUSTED_ORIGINS", "").split(",")
        cors_origins = os.getenv("CORS_ALLOWED_ORIGINS", "").split(",")
        
        return SecurityConfig(
            secret_key=os.getenv("SECRET_KEY", ""),
            allowed_hosts=[h.strip() for h in allowed_hosts if h.strip()],
            csrf_trusted_origins=[o.strip() for o in csrf_origins if o.strip()],
            cors_allowed_origins=[o.strip() for o in cors_origins if o.strip()],
            debug=os.getenv("DEBUG", "False").lower() == "true",
            secure_ssl_redirect=os.getenv("SECURE_SSL_REDIRECT", "True").lower() == "true",
        )
    
    def _load_logging_config(self) -> LoggingConfig:
        """Load logging configuration"""
        return LoggingConfig(
            level=os.getenv("LOG_LEVEL", "INFO"),
            format=os.getenv("LOG_FORMAT", "json"),
            file_path=os.getenv("LOG_FILE_PATH"),
            sentry_dsn=os.getenv("SENTRY_DSN"),
            sentry_environment=os.getenv("SENTRY_ENVIRONMENT"),
            sentry_traces_sample_rate=float(os.getenv("SENTRY_TRACES_SAMPLE_RATE", "0.1")),
        )
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value"""
        keys = key.split(".")
        value = self._config
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
                if value is None:
                    return default
            else:
                return default
        return value
    
    def get_database_config(self, module: str = "website") -> DatabaseConfig:
        """Get database configuration for a module"""
        return self._config["databases"].get(module, self._config["databases"]["website"])
    
    def get_redis_config(self) -> RedisConfig:
        """Get Redis configuration"""
        return self._config["redis"]
    
    def get_celery_config(self) -> CeleryConfig:
        """Get Celery configuration"""
        return self._config["celery"]
    
    def get_security_config(self) -> SecurityConfig:
        """Get security configuration"""
        return self._config["security"]
    
    def get_logging_config(self) -> LoggingConfig:
        """Get logging configuration"""
        return self._config["logging"]
    
    def get_service_url(self, service: str) -> str:
        """Get service URL"""
        return self._config["services"].get(f"{service}_url", self._config["base_url"])


# Global instance
config = UnifiedConfig()


def get_config() -> UnifiedConfig:
    """Get the global configuration instance"""
    return config








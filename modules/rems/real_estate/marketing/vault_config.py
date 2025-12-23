# Vault Configuration for Meta Connector

# Django settings configuration
META_VAULT_CONFIG = {
    'BACKEND': 'hashicorp',  # Options: 'hashicorp', 'aws', 'azure', 'custom'
    'VAULT_URL': 'https://vault.yourcompany.com:8200',
    'VAULT_TOKEN': os.getenv('VAULT_TOKEN'),  # From environment variable
    'VAULT_MOUNT_POINT': 'secret',  # Mount point for secrets
    'VAULT_PATH_PREFIX': 'marketing/meta',  # Path prefix for Meta tokens
    'SSL_VERIFY': True,  # Verify SSL certificates
    'TIMEOUT': 30,  # Request timeout in seconds
}

# Alternative AWS Secrets Manager configuration
META_VAULT_CONFIG = {
    'BACKEND': 'aws',
    'REGION': 'us-east-1',
    'SECRET_PREFIX': 'urbanhive/marketing/meta/',
    'ACCESS_KEY_ID': os.getenv('AWS_ACCESS_KEY_ID'),
    'SECRET_ACCESS_KEY': os.getenv('AWS_SECRET_ACCESS_KEY'),
}

# Alternative Azure Key Vault configuration
META_VAULT_CONFIG = {
    'BACKEND': 'azure',
    'VAULT_URL': 'https://urbanhive-meta-kv.vault.azure.net/',
    'CLIENT_ID': os.getenv('AZURE_CLIENT_ID'),
    'CLIENT_SECRET': os.getenv('AZURE_CLIENT_SECRET'),
    'TENANT_ID': os.getenv('AZURE_TENANT_ID'),
}

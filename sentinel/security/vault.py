"""
Credential Vaulting: Secure credential management
"""
from typing import Optional, Dict, Any
import os
from ..config import SentinelConfig


class CredentialVault:
    """Manages secure credential storage and retrieval"""
    
    def __init__(self, config: SentinelConfig):
        self.config = config
        self._initialize_vault()
    
    def _initialize_vault(self):
        """Initialize vault based on provider"""
        if self.config.security.vault_provider == "aws_secrets":
            try:
                import boto3
                self.secrets_client = boto3.client(
                    'secretsmanager',
                    region_name=self.config.security.aws_region
                )
            except ImportError:
                print("boto3 not available, using environment variables")
                self.secrets_client = None
        else:
            self.secrets_client = None
    
    def get_credential(self, key: str) -> Optional[str]:
        """Get credential from vault"""
        if self.config.security.vault_provider == "aws_secrets" and self.secrets_client:
            try:
                response = self.secrets_client.get_secret_value(SecretId=key)
                return response['SecretString']
            except Exception as e:
                print(f"Error retrieving secret from AWS: {e}")
                return None
        
        elif self.config.security.vault_provider == "1password":
            # Integration with 1Password CLI or API
            # This would require 1Password CLI or API setup
            try:
                import subprocess
                result = subprocess.run(
                    ["op", "read", f"op://Private/{key}"],
                    capture_output=True,
                    text=True
                )
                if result.returncode == 0:
                    return result.stdout.strip()
            except Exception as e:
                print(f"Error retrieving secret from 1Password: {e}")
                return None
        
        else:
            # Fallback to environment variables
            return os.getenv(key)
    
    def get_credentials(self, keys: Dict[str, str]) -> Dict[str, Optional[str]]:
        """Get multiple credentials"""
        credentials = {}
        for name, key in keys.items():
            credentials[name] = self.get_credential(key)
        return credentials

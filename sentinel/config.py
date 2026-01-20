"""
Configuration management for Sentinel
"""
import os
from typing import Optional
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()


class LLMConfig(BaseModel):
    """LLM provider configuration"""
    provider: str = "openai"  # openai, anthropic
    api_key: Optional[str] = None
    model: str = "gpt-4-vision-preview"  # or claude-3-opus
    temperature: float = 0.3
    max_tokens: int = 2000


class VectorDBConfig(BaseModel):
    """Vector database configuration"""
    provider: str = "chroma"  # chroma, pinecone
    persist_directory: str = "./data/vectordb"
    collection_name: str = "page_embeddings"


class SecurityConfig(BaseModel):
    """Security configuration"""
    vault_provider: str = "env"  # env, 1password, aws_secrets
    aws_region: Optional[str] = None
    pii_masking_enabled: bool = True
    pii_patterns: list[str] = [
        r'\b\d{3}-\d{2}-\d{4}\b',  # SSN
        r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b',  # Credit card
        r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',  # Email
    ]


class BrowserConfig(BaseModel):
    """Browser configuration"""
    browsers: list[str] = ["chromium", "firefox", "webkit"]
    headless: bool = True
    viewport_width: int = 1920
    viewport_height: int = 1080
    timeout: int = 30000


class ScoringConfig(BaseModel):
    """Scoring algorithm weights"""
    w_coverage: float = 0.4
    w_reliability: float = 0.4
    w_bugs: float = 0.2
    critical_bug_weight: int = 10
    warning_bug_weight: int = 1


class SentinelConfig(BaseModel):
    """Main Sentinel configuration"""
    llm: LLMConfig = LLMConfig()
    vectordb: VectorDBConfig = VectorDBConfig()
    security: SecurityConfig = SecurityConfig()
    browser: BrowserConfig = BrowserConfig()
    scoring: ScoringConfig = ScoringConfig()
    max_parallel_workers: int = 15
    telemetry_dir: str = "./data/telemetry"
    max_retries: int = 3
    self_healing_enabled: bool = True

    @classmethod
    def from_env(cls) -> "SentinelConfig":
        """Load configuration from environment variables"""
        config = cls()
        
        # LLM config
        if os.getenv("OPENAI_API_KEY"):
            config.llm.provider = "openai"
            config.llm.api_key = os.getenv("OPENAI_API_KEY")
        elif os.getenv("ANTHROPIC_API_KEY"):
            config.llm.provider = "anthropic"
            config.llm.api_key = os.getenv("ANTHROPIC_API_KEY")
        
        # Security config
        config.security.vault_provider = os.getenv("VAULT_PROVIDER", "env")
        config.security.aws_region = os.getenv("AWS_REGION")
        
        return config

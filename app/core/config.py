from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    # LLM config
    model_provider: str = "openai"
    model_name: str = "gpt-4o-mini"
    
    # API Keys
    openai_api_key: Optional[str] = None
    groq_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    google_api_key: Optional[str] = None
    
    # DB Config
    database_url: str = "sqlite:///./data/hr_agent.db"
    
    # Embeddings
    embedding_model: Optional[str] = None # Will default to local HuggingFace if None

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()

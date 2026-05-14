from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_groq import ChatGroq
from langchain_google_genai import ChatGoogleGenerativeAI
from app.core.config import settings
from typing import Any

def get_llm(temperature: float = 0.0) -> Any:
    """Returns the configured LangChain chat model based on .env settings."""
    provider = settings.model_provider.lower()
    
    if provider == "openai":
        return ChatOpenAI(
            model=settings.model_name, 
            temperature=temperature,
            api_key=settings.openai_api_key
        )
    elif provider == "anthropic":
        return ChatAnthropic(
            model=settings.model_name,
            temperature=temperature,
            api_key=settings.anthropic_api_key
        )
    elif provider == "groq":
        return ChatGroq(
            model=settings.model_name,
            temperature=temperature,
            api_key=settings.groq_api_key
        )
    elif provider == "google" or provider == "gemini":
        return ChatGoogleGenerativeAI(
            model=settings.model_name,
            temperature=temperature,
            google_api_key=settings.google_api_key
        )
    else:
        # Fallback to OpenAI if incorrectly configured
        return ChatOpenAI(
            model="gpt-4o-mini", 
            temperature=temperature,
            api_key=settings.openai_api_key
        )

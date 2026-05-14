from langchain_openai import OpenAIEmbeddings
from langchain_community.embeddings import HuggingFaceEmbeddings
from app.core.config import settings
from typing import Any

def get_embeddings_model() -> Any:
    """Returns the embedding model (OpenAI or Local HuggingFace)."""
    if settings.model_provider.lower() == "openai" and settings.openai_api_key:
        model_name = settings.embedding_model or "text-embedding-3-small"
        return OpenAIEmbeddings(
            model=model_name,
            api_key=settings.openai_api_key
        )
    else:
        # Default to local BGE small for non-OpenAI or fallback
        model_name = settings.embedding_model or "BAAI/bge-small-en-v1.5"
        return HuggingFaceEmbeddings(
            model_name=model_name,
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )

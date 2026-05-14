import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from app.core.embeddings import get_embeddings_model
from typing import List, Tuple

def get_embedding(text: str) -> List[float]:
    """Get dense embedding for a given text."""
    if not text or not text.strip():
        return [0.0] * 384 # fallback dimension, though shouldn't happen with valid inputs
    
    embedder = get_embeddings_model()
    # Ensure text is clean and within reasonable length
    text = text[:8000] 
    return embedder.embed_query(text)

def calculate_cosine_similarity(text1: str, text2: str) -> float:
    """Calculate semantic similarity between two texts (0.0 to 1.0)."""
    if not text1 or not text2:
        return 0.0
        
    vec1 = get_embedding(text1)
    vec2 = get_embedding(text2)
    
    # Sklearn expects 2D arrays
    v1_arr = np.array(vec1).reshape(1, -1)
    v2_arr = np.array(vec2).reshape(1, -1)
    
    sim = cosine_similarity(v1_arr, v2_arr)[0][0]
    # Handle minor precision issues
    return max(0.0, min(1.0, float(sim)))

def calculate_list_similarity(list1: List[str], list2: List[str]) -> float:
    """Calculate similarity between two lists of items (e.g., skills)."""
    if not list1 or not list2:
        return 0.0
        
    text1 = " ".join(list1)
    text2 = " ".join(list2)
    
    return calculate_cosine_similarity(text1, text2)

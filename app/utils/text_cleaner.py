import re

def clean_text(text: str) -> str:
    """Cleans extracted text by removing extra spaces, newlines, and non-ASCII junk."""
    if not text:
        return ""
    
    # Replace multiple spaces with a single space
    text = re.sub(r'[ \t]+', ' ', text)
    
    # Remove spaces before newlines
    text = re.sub(r' \n', '\n', text)
    
    # Replace multiple newlines with a single newline
    text = re.sub(r'\n+', '\n', text)
    
    # Strip leading/trailing whitespaces
    text = text.strip()
    
    return text

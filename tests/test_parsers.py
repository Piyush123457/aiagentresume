import pytest
from app.utils.text_cleaner import clean_text

def test_clean_text():
    raw_text = "  This   is \n\n a test   \n text.  "
    cleaned = clean_text(raw_text)
    assert cleaned == "This is\n a test\n text."

def test_clean_text_empty():
    assert clean_text("") == ""
    assert clean_text(None) == ""

"""Text forms shared by the video builder and the no-media gates (meta_check.py): this module imports nothing heavy, so
reading it never starts the TTS venv."""
import re

def written(text):
    """Captions and chapter titles use written forms: 'S-M-S' → 'SMS', 'P-zero' → 'P0'."""
    # a plural or possessive stays attached: 'S-L-Os' → 'SLOs' (the old pattern stopped before the s: 'SL-Os')
    text = re.sub(r"\b[A-Z](?:-[A-Z])+(?:'?s)?\b", lambda m: m.group(0).replace("-", ""), text)
    for w, d in (("zero", "0"), ("one", "1"), ("two", "2")):
        text = re.sub(rf"\bP-{w}\b", f"P{d}", text)
    return text

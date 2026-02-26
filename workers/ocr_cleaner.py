import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.models import OcrCleanerOutput
from workers.llm_client import LocalLLMClient

def clean_ocr_text(raw_text: str) -> OcrCleanerOutput:
    client = LocalLLMClient()
    prompt = f"""
    You are an expert editor. Clean OCR errors, headers, and footers from this text.
    DO NOT translate. Keep the original language.
    Text: {raw_text}
    """
    return client.generate_structured(prompt, OcrCleanerOutput)

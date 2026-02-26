import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.models import ClassifierOutput
from workers.llm_client import LocalLLMClient

def classify_chunk(page_text: str) -> ClassifierOutput:
    client = LocalLLMClient()
    prompt = f"""
    You are a strict document classifier. Analyze the following page text and classify it.
    Use the provided Pydantic JSON schema strictly.
    Text: {page_text[:1000]}...
    """
    return client.generate_structured(prompt, ClassifierOutput)

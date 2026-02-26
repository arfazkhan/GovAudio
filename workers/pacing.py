import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.models import PacingOutput
from workers.llm_client import LocalLLMClient

def inject_pacing(clean_text: str) -> PacingOutput:
    """
    Translates structural spacing into Sarvam-optimized punctuation.
    (Max 2500 characters for Bulbul v3).
    """
    if len(clean_text) > 2500:
        raise ValueError("FATAL: Text exceeds 2500 characters. Orchestrator must pre-chunk before sending here.")
        
    client = LocalLLMClient()
    prompt = f"""
    You are a voice director preparing text for Sarvam AI Bulbul TTS.
    Add natural pauses and hesitations using only punctuation:
    - Use ',' for short pauses
    - Use '...' for hesitation or trailing off
    - Ensure formatting is plain text, NO SSML.
    Text: {clean_text}
    """
    return client.generate_structured(prompt, PacingOutput)

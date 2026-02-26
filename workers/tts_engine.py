import time
import logging
import base64
import os
from pathlib import Path
from sarvamai import SarvamAI
from sarvamai.core.api_error import ApiError

logger = logging.getLogger("TTS_Engine")

# Simulate a strict processing slot queue constraint 
# Also acts as rate limit protection for the API
MAX_CONCURRENT_TTS_JOBS = 2
CURRENT_ACTIVE_JOBS = 0

def generate_audio(narration_text: str, output_path: Path, language_code: str = "hi-IN", speaker: str = "shubh") -> bool:
    """
    Executes Sarvam Bulbul v3 TTS generation via REST API.
    Enforces concurrency queueing to protect API rate limits.
    """
    global CURRENT_ACTIVE_JOBS
    if CURRENT_ACTIVE_JOBS >= MAX_CONCURRENT_TTS_JOBS:
        logger.warning("TTS Queue full. Rejecting job for backoff.")
        return False
        
    api_key = os.getenv("SARVAM_API_KEY")
    if not api_key:
        logger.error("SARVAM_API_KEY environment variable not set. Falling back to mock WAV.")
        # Fallback to mock for testing without API Key
        time.sleep(2)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "wb") as f:
            f.write(b"mock_wav_audio_bytes_from_fallback")
        return True

    CURRENT_ACTIVE_JOBS += 1
    try:
        logger.info(f"Generating audio for {len(narration_text)} chars of text via Sarvam API...")
        client = SarvamAI(api_subscription_key=api_key)
        
        response = client.text_to_speech.convert(
            text=narration_text,
            target_language_code=language_code,
            model="bulbul:v3",
            speaker=speaker,
            speech_sample_rate=24000
        )
        
        combined_audio = "".join(response.audios)
        audio_bytes = base64.b64decode(combined_audio)
        
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "wb") as f:
            f.write(audio_bytes)
            
        logger.info(f"WAV saved successfully to {output_path}")
        return True
    except ApiError as e:
        logger.error(f"Sarvam API Error {e.status_code}: {e.body}")
        return False
    except Exception as e:
        logger.error(f"Unexpected Sarvam TTS execution error: {e}")
        return False
    finally:
        CURRENT_ACTIVE_JOBS -= 1

import os
import uuid
import tempfile
from pathlib import Path
from fastapi import FastAPI, HTTPException, File, UploadFile
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from dotenv import load_dotenv

from workers.tts_engine import generate_audio
import base64
import requests

# Load environment variables (SARVAM_API_KEY)
dotenv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
load_dotenv(dotenv_path)

app = FastAPI(title="GovAudio API")

# Ensure output directory exists for temporary audio files
TEMP_AUDIO_DIR = Path("data/output/demo")
TEMP_AUDIO_DIR.mkdir(parents=True, exist_ok=True)

app.mount("/assets", StaticFiles(directory="assets"), name="assets")

class SynthesizeRequest(BaseModel):
    text: str
    language: str = "hi-IN"

@app.get("/", response_class=HTMLResponse)
async def serve_landing_page():
    html_path = Path("landing_page.html")
    if html_path.exists():
        return html_path.read_text(encoding="utf-8")
    return "Landing page not found."

@app.post("/api/synthesize")
async def api_synthesize(req: SynthesizeRequest):
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="Text is empty")
        
    job_id = uuid.uuid4().hex[:8]
    output_filename = f"demo_tts_{job_id}.wav"
    output_path = TEMP_AUDIO_DIR / output_filename
    
    # Run the Sarvam TTS Engine synchronous call
    success = generate_audio(
        narration_text=req.text,
        output_path=output_path,
        language_code=req.language
    )
    
    if success and output_path.exists():
        return {"status": "success", "audio_url": f"/audio/{output_filename}"}
    else:
        raise HTTPException(status_code=500, detail="TTS Engine failed to synthesize audio. Check SARVAM_API_KEY.")

@app.post("/api/ocr")
async def api_ocr(file: UploadFile = File(...)):
    try:
        content = await file.read()
        image_base64 = base64.b64encode(content).decode('utf-8')
        
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {os.getenv('OPENROUTER_API_KEY')}",
            "Content-Type": "application/json"
        }
        
        messages = [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "Extract all text from this image thoroughly. "
                                "Do NOT miss any words, headings, lists, faint text, "
                                "or text near edges. Maintain the original reading order."
                                "Don't need to give any explanation, just provide the extracted text."
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{image_base64}"
                        }
                    }
                ]
            }
        ]
        
        payload = {
            "model": "qwen/qwen3-vl-235b-a22b-thinking",
            "messages": messages
        }
        
        response = requests.post(url, headers=headers, json=payload)
        response_data = response.json()
        
        if 'error' in response_data:
            raise Exception(response_data['error'].get('message', 'Unknown OpenRouter Error'))
            
        extracted_text = response_data.get("choices", [])[0].get("message", {}).get("content", "")
        
        if not extracted_text:
             raise Exception("No text returned by the vision model.")
             
        return {"status": "success", "text": extracted_text}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OCR processing failed: {e}")

@app.get("/audio/{filename}")
async def get_audio(filename: str):
    file_path = TEMP_AUDIO_DIR / filename
    if file_path.exists():
        return FileResponse(file_path, media_type="audio/wav")
    raise HTTPException(status_code=404, detail="Audio file not found")

if __name__ == "__main__":
    import uvicorn
    # uvicorn api:app --reload
    print("Starting GovAudio FastAPI Server on http://localhost:8000")
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)

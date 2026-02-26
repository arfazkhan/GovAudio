import os
import base64
import requests
from dotenv import load_dotenv

def test_qwen_ocr(image_path: str):
    # Load .env assuming the script runs from the project root
    load_dotenv()
    
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        print("Error: OPENROUTER_API_KEY could not be loaded from .env")
        return
        
    print(f"Loading image from {image_path}...")
    try:
        with open(image_path, "rb") as image_file:
            content = image_file.read()
            image_base64 = base64.b64encode(content).decode('utf-8')
    except Exception as e:
        print(f"Error reading image: {e}")
        return

    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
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
    
    print("Initiating request to OpenRouter API (qwen/qwen3-vl-235b-a22b-thinking)...")
    try:
        response = requests.post(url, headers=headers, json=payload)
        response_data = response.json()
        
        if 'error' in response_data:
            print(f"\n[API ERROR] {response_data['error'].get('message', 'Unknown')}")
            return
            
        extracted_text = response_data.get("choices", [])[0].get("message", {}).get("content", "")
        
        print("\n=== EXTRACTED OCR TEXT ===\n")
        print(extracted_text)
        print("\n==========================")
        
    except Exception as e:
        print(f"\n[EXECUTION ERROR] {e}")

if __name__ == "__main__":
    test_image_path = r"d:\Work\Govt\Screenshot 2026-02-26 061203.png"
    test_qwen_ocr(test_image_path)

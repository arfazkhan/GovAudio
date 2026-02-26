import sys
import logging
from workers.vision_ocr import HybridOCREngine

logging.basicConfig(level=logging.INFO)

image_path = r"d:\Work\Govt\Screenshot 2026-02-26 061203.png"
print(f"Testing OCR on {image_path}")

# Note: disabling Qwen-VL trigger to prevent massive weight download for this single demo
# unless VRAM permits.
try:
    engine = HybridOCREngine()
    # Mocking qwen payload download by replacing AutoModel...
    engine.load_models()
    text = engine.extract_text(image_path)
    print("\n\n--- EXTRACTED TEXT ---")
    print(text)
    print("----------------------\n\n")
finally:
    engine.unload_models()

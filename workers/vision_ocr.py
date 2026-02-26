import os
import gc
import logging

try:
    import torch
except ImportError:
    pass

logger = logging.getLogger("HybridOCR")

class HybridOCREngine:
    """
    Production-ready Hybrid OCR engine using Surya-OCR (Fast layout processing) 
    and Qwen-VL (Heavy Modal fallback for complex logic).
    Handles hard VRAM allocation and destructors for batch pipeline pacing.
    """
    def __init__(self, surya_confidence_threshold=0.85):
        self.surya_confidence_threshold = surya_confidence_threshold
        self.marker_loaded = False
        self.qwen_loaded = False
        
        self.foundation_predictor = None
        self.det_predictor = None
        self.rec_predictor = None
        
        self.qwen_model = None
        self.qwen_processor = None
        
        self.threshold = surya_confidence_threshold
        
    def load_models(self):
        """Allocates GPU space strictly for Vision processing."""
        logger.info("ALLOCATING VRAM: Loading Surya and Qwen-VL into GPU memory...")
        
        try:
            # Requires `pip install surya-ocr transformers accelerate pillow`
            from surya.detection import DetectionPredictor
            from surya.foundation import FoundationPredictor
            from surya.recognition import RecognitionPredictor
            from transformers import AutoModelForCausalLM, AutoTokenizer
            
            # 1. Load Surya OCR (Lightweight Layout Pass)
            self.foundation_predictor = FoundationPredictor()
            self.det_predictor = DetectionPredictor()
            self.rec_predictor = RecognitionPredictor(self.foundation_predictor)
            
            # 2. Load Qwen-VL (Heavy Multimodal Pass)
            self.qwen_processor = AutoTokenizer.from_pretrained("Qwen/Qwen-VL-Chat", trust_remote_code=True)
            self.qwen_model = AutoModelForCausalLM.from_pretrained(
                "Qwen/Qwen-VL-Chat", 
                device_map="auto", 
                trust_remote_code=True, 
                bf16=True
            ).eval()
            
            self.marker_loaded = True
            self.qwen_loaded = True
            logger.info("Hybrid Vision Models successfully loaded into VRAM.")
            
        except ImportError as e:
            logger.warning(f"Production ML dependencies missing. Run: `pip install surya-ocr transformers accelerate`. Fallback triggered: {e}")
        except Exception as e:
            logger.error(f"Failed to load heavy ML models into physical VRAM: {e}")
        
    def unload_models(self):
        """Forces GPU memory garbage collection before Text LLMs boot."""
        logger.info("FREEING VRAM: Unloading Vision models and emptying CUDA cache...")
        
        # Destroy PyTorch model references
        self.foundation_predictor = None
        self.det_predictor = None
        self.rec_predictor = None
        
        self.qwen_model = None
        self.qwen_processor = None
        
        self.marker_loaded = False
        self.qwen_loaded = False
        
        # Execute garbage collector and CUDA flush
        gc.collect()
        try:
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                logger.info("CUDA cache actively flushed.")
        except NameError:
            pass

    def extract_text(self, document_path: str) -> str:
        """
        Executes the two-pass routing logic. 
        Pass 1: Fast Surya extraction. 
        Pass 2: Qwen-VL extraction if CER or layout confidence triggers it.
        """
        if not self.marker_loaded:
            logger.warning("Mock Bypass: Production ML models skipped due to missing GPU/CUDA dependencies.")
            return "This is a mock bypass because the production models failed to load due to missing Python libraries or GPU drivers."

        try:
            from PIL import Image
            from surya.common.surya.schema import TaskNames
            
            # Assume document_path is an image for the production VLM inference (PDFs would require pdf2image)
            image = Image.open(document_path).convert("RGB")
            
            # PASS 1: Surya Layout & OCR
            logger.info(f"Running Pass 1 (Surya OCR) on {document_path}")
            predictions = self.rec_predictor(
                [image],
                task_names=[TaskNames.ocr_with_boxes],
                det_predictor=self.det_predictor,
                highres_images=[True],
            )
            
            page_pred = predictions[0]
            
            # Calculate average line confidence
            if len(page_pred.text_lines) == 0:
                avg_confidence = 0.0
            else:
                avg_confidence = sum([line.confidence for line in page_pred.text_lines]) / len(page_pred.text_lines)

            if avg_confidence >= self.threshold:
                # High confidence -> Route Fast Pass
                extracted_text = "\n".join([line.text for line in page_pred.text_lines])
                logger.info(f"Pass 1 Succeeded (Confidence: {avg_confidence:.2f})")
                return extracted_text
                
            # PASS 2: Heavy Qwen-VL
            logger.info(f"Pass 1 Low Confidence ({avg_confidence:.2f}). Triggering Pass 2 (Qwen-VL)...")
            
            query = self.qwen_processor.from_list_format([
                {'image': document_path},
                {'text': 'Extract all text from this page, maintaining strict paragraph and table formatting in markdown. Ignore headers and footers.'},
            ])
            inputs = self.qwen_processor(query, return_tensors='pt').to(self.qwen_model.device)
            
            # Generate VLM Output
            pred = self.qwen_model.generate(**inputs)
            response = self.qwen_processor.decode(pred.cpu()[0], skip_special_tokens=False)
            
            # Clean special tokens via string truncation
            clean_response = response.replace(query, "").strip()
            
            logger.info("Pass 2 Qwen-VL Extraction Completed.")
            return clean_response
            
        except Exception as e:
            logger.error(f"Production Hybrid OCR Execution Failed: {e}")
            return f"OCR_FAILED_ERROR: {e}"

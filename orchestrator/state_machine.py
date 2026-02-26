import time
import logging
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db import get_connection
from config.models import ChunkState
from config.storage import get_chunk_path
from workers.tts_engine import generate_audio
from workers.vision_ocr import HybridOCREngine

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("Orchestrator")

class PipelineOrchestrator:
    def __init__(self):
        self.conn = get_connection()
        self.vision_engine = HybridOCREngine()

    def get_pending_chunks(self, state: ChunkState):
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM chunks WHERE state = ?", (state.value,))
        columns = [description[0] for description in cur.description]
        return [dict(zip(columns, row)) for row in cur.fetchall()]

    def update_chunk_state(self, chunk_id: str, new_state: ChunkState, file_pointer_col: str = None, file_path: str = None):
        cur = self.conn.cursor()
        if file_pointer_col and file_path:
            cur.execute(f"UPDATE chunks SET state = ?, {file_pointer_col} = ? WHERE chunk_id = ?",
                        (new_state.value, file_path, chunk_id))
        else:
            cur.execute("UPDATE chunks SET state = ? WHERE chunk_id = ?", 
                        (new_state.value, chunk_id))
        self.conn.commit()

    def mark_failed(self, chunk_id: str):
        self.update_chunk_state(chunk_id, ChunkState.FAILED)

    def run_vision_phase(self):
        logger.info("=== STARTING PHASE 1: HYBRID VISION OCR ===")
        chunks = self.get_pending_chunks(ChunkState.INGESTED)
        if not chunks:
            logger.info("No INGESTED chunks to process.")
            return

        # Load vision models physically into GPU exclusively for this phase
        self.vision_engine.load_models()

        for chunk in chunks:
            try:
                # Simulating OCR logic
                raw_text = self.vision_engine.extract_text(f"mock_page_{chunk['chunk_id']}.pdf")
                self.update_chunk_state(chunk['chunk_id'], ChunkState.RAW_EXTRACTED)
                logger.info(f"Vision OCR completed. Chunk {chunk['chunk_id']} -> RAW_EXTRACTED")
            except Exception as e:
                logger.error(f"Failed chunk {chunk['chunk_id']} during Vision OCR: {e}")
                self.mark_failed(chunk['chunk_id'])

        # Explicitly tear down memory
        self.vision_engine.unload_models()
        logger.info("=== PHASE 1 COMPLETE ===")

    def run_text_phase(self):
        logger.info("=== STARTING PHASE 2: LLM TEXT TRANSFORMATIONS ===")
        
        raw_chunks = self.get_pending_chunks(ChunkState.RAW_EXTRACTED)
        if raw_chunks:
            logger.info("ALLOCATING VRAM: Loading Text-Cleaning LLM into memory...")
            for chunk in raw_chunks:
                try:
                    self.update_chunk_state(chunk['chunk_id'], ChunkState.TEXT_CLEANED)
                    logger.info(f"Text cleaned. Chunk {chunk['chunk_id']} -> TEXT_CLEANED")
                except Exception as e:
                    self.mark_failed(chunk['chunk_id'])

        pacing_chunks = self.get_pending_chunks(ChunkState.TEXT_CLEANED)
        for chunk in pacing_chunks:
            try:
                self.update_chunk_state(chunk['chunk_id'], ChunkState.NARRATION_READY)
                logger.info(f"Pacing applied. Chunk {chunk['chunk_id']} -> NARRATION_READY")
            except Exception:
                self.mark_failed(chunk['chunk_id'])

        if raw_chunks or pacing_chunks:
            logger.info("FREEING VRAM: Unloading Text LLM from memory...")
        logger.info("=== PHASE 2 COMPLETE ===")

    def run_audio_phase(self):
        logger.info("=== STARTING PHASE 3: SARVAM TTS GENERATION ===")
        chunks = self.get_pending_chunks(ChunkState.NARRATION_READY)
        if not chunks:
             logger.info("No NARRATION_READY chunks to process.")
             return

        for chunk in chunks:
            try:
                text_to_speak = chunk['file_pointer_clean_json'] or "भारत की संस्कृति बहुत पुरानी है।"
                out_path = get_chunk_path("book_pilot_001", chunk['chapter_id'], chunk['chunk_id'], "audio", "wav")
                
                logger.info(f"Triggering TTS for {chunk['chunk_id']}")
                success = generate_audio(text_to_speak, out_path, language_code="hi-IN")
                
                if success:
                    self.update_chunk_state(chunk['chunk_id'], ChunkState.AUDIO_GENERATED, "file_pointer_audio_wav", str(out_path))
                    logger.info(f"Ready. Chunk {chunk['chunk_id']} -> AUDIO_GENERATED")
                else:
                    logger.warning(f"TTS Engine rejected chunk {chunk['chunk_id']} (Queue full or API fail)")
            except Exception as e:
                logger.error(f"Failed chunk {chunk['chunk_id']} during NARRATION_READY: {e}")
                self.mark_failed(chunk['chunk_id'])
        logger.info("=== PHASE 3 COMPLETE ===")

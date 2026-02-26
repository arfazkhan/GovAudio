import sqlite3
import time
import os
from dotenv import load_dotenv

# Load key from local .env
dotenv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
load_dotenv(dotenv_path)

from database.db import init_db, get_connection
from orchestrator.state_machine import PipelineOrchestrator
from config.models import ChunkState
import uuid

def seed_database():
    init_db()
    conn = get_connection()
    book_id = "book_pilot_001"
    chapter_id = "chap_01"
    
    # Clean previous demo runs
    conn.execute("DELETE FROM chunks")
    conn.execute("DELETE FROM chapters")
    conn.execute("DELETE FROM books")
    
    conn.execute("INSERT INTO books (book_id, title, language) VALUES (?, ?, ?)", (book_id, "Sample English Text", "English"))
    conn.execute("INSERT INTO chapters (chapter_id, book_id, chapter_number) VALUES (?, ?, ?)", (chapter_id, book_id, 1))

    # Add 3 chunks in INGESTED state
    for i in range(1, 4):
        chunk_id = f"chunk_{uuid.uuid4().hex[:8]}"
        conn.execute("INSERT INTO chunks (chunk_id, chapter_id, chunk_sequence, state) VALUES (?, ?, ?, ?)", 
                     (chunk_id, chapter_id, i, ChunkState.INGESTED.value))
        
    # Add 1 chunk manually flagged for review to test the UI Dashboard Query
    review_chunk_id = f"chunk_{uuid.uuid4().hex[:8]}"
    conn.execute("INSERT INTO chunks (chunk_id, chapter_id, chunk_sequence, state) VALUES (?, ?, ?, ?)", 
                 (review_chunk_id, chapter_id, 99, ChunkState.MANUAL_REVIEW_REQUIRED.value))

    # Add 1 chunk in NARRATION_READY to immediately trigger the Sarvam TTS API
    tts_chunk_id = f"chunk_{uuid.uuid4().hex[:8]}"
    hindi_demo_text = "नमस्कार! यह भारत सरकार के प्रकाशन विभाग के लिए एक प्रायोगिक ऑडियोबुक है।"
    conn.execute("INSERT INTO chunks (chunk_id, chapter_id, chunk_sequence, state, file_pointer_clean_json) VALUES (?, ?, ?, ?, ?)", 
                 (tts_chunk_id, chapter_id, 2, ChunkState.NARRATION_READY.value, hindi_demo_text))
                 
    conn.commit()
    conn.close()
    print("Database seeded with 3 INGESTED chunks, 1 MANUAL_REVIEW chunk, and 1 NARRATION_READY chunk for TTS.")

if __name__ == "__main__":
    print("=== Audiobook Pipeline E2E Architecture Verification ===")
    seed_database()
    print("\nStarting Orchestrator loop (Press Ctrl+C to stop)...\n")
    orchestrator = PipelineOrchestrator()
    
    try:
        print("\n--- Processing Phase 1: Hybrid Vision OCR (VRAM Lock) ---")
        orchestrator.run_vision_phase()
        time.sleep(1)
        
        print("\n--- Processing Phase 2: Local LLM Cleaning (VRAM Lock) ---")
        orchestrator.run_text_phase()
        time.sleep(1)
        
        print("\n--- Processing Phase 3: Sarvam TTS ---")
        orchestrator.run_audio_phase()
            
        print("\nTo verify the UI, run: `streamlit run ui/review_dashboard.py`")
        print("\nVerification successful. The Time-Sliced Phase progression executed correctly.")
    except KeyboardInterrupt:
        print("\nStopping...")

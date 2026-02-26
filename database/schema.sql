CREATE TABLE IF NOT EXISTS books (
    book_id TEXT PRIMARY KEY,
    title TEXT,
    language TEXT,
    total_chapters INTEGER,
    status TEXT -- 'INGESTED', 'PROCESSING', 'COMPLETED', 'FAILED'
);

CREATE TABLE IF NOT EXISTS chapters (
    chapter_id TEXT PRIMARY KEY,
    book_id TEXT,
    chapter_number INTEGER,
    status TEXT,
    FOREIGN KEY(book_id) REFERENCES books(book_id)
);

CREATE TABLE IF NOT EXISTS chunks (
    chunk_id TEXT PRIMARY KEY,
    chapter_id TEXT,
    chunk_sequence INTEGER,
    state TEXT NOT NULL CHECK (state IN ('INGESTED', 'RAW_EXTRACTED', 'TEXT_CLEANED', 'NARRATION_READY', 'AUDIO_GENERATED', 'MANUAL_REVIEW_REQUIRED', 'FAILED', 'QA_APPROVED', 'STITCHED')),
    retry_count INTEGER DEFAULT 0,
    file_pointer_raw_pdf TEXT,
    file_pointer_ocr_json TEXT,
    file_pointer_clean_json TEXT,
    file_pointer_ssml_json TEXT,
    file_pointer_audio_wav TEXT,
    latest_checksum TEXT, -- SHA-256 for integrity
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(chapter_id) REFERENCES chapters(chapter_id)
);

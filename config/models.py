from pydantic import BaseModel, Field
from enum import Enum
from typing import Optional

# Ensure Deterministic States as dictated by architecture
class ChunkState(str, Enum):
    INGESTED = "INGESTED"
    RAW_EXTRACTED = "RAW_EXTRACTED"
    TEXT_CLEANED = "TEXT_CLEANED"
    NARRATION_READY = "NARRATION_READY"
    AUDIO_GENERATED = "AUDIO_GENERATED"
    QA_APPROVED = "QA_APPROVED"
    STITCHED = "STITCHED"
    MANUAL_REVIEW_REQUIRED = "MANUAL_REVIEW_REQUIRED"
    FAILED = "FAILED"

class ContentTypeEnum(str, Enum):
    CONTENT = "CONTENT"
    INDEX = "INDEX"
    TITLE = "TITLE"
    GARBAGE = "GARBAGE"

# Enforce strict outputs for the LLM workers to prevent hallucination routes
class ClassifierOutput(BaseModel):
    content_type: ContentTypeEnum = Field(description="The strict functional category of this page chunk.")
    reasoning: str = Field(description="Brief, deterministic explanation for the classification.")

class OcrCleanerOutput(BaseModel):
    clean_text: str = Field(description="The cleaned text, free of OCR artifacts, headers, and footers. Do not translate.")

class PacingOutput(BaseModel):
    narration_text: str = Field(description="The text fully formatted with punctuation (...) for pacing and prosody. Max 2500 characters.")

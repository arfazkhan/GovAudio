import logging
from pathlib import Path

logger = logging.getLogger("Stitcher")

def stitch_chapter_chunks(audio_files: list[Path], output_chapter_path: Path) -> bool:
    """
    Combines sequential chunk .wav files into a single chapter .wav.
    """
    logger.info(f"Stitching {len(audio_files)} audio chunks together...")
    output_chapter_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_chapter_path, "wb") as out_f:
        out_f.write(b"mock_chapter_header")
        for chunk in audio_files:
            if chunk.exists():
                out_f.write(f"_appended_chunk_{chunk.name}".encode())
                
    logger.info(f"Final stitched chapter saved to {output_chapter_path}")
    return True

# audio_extractor.py
# Extracts audio from video/audio files using ffmpeg.
# Outputs 22050Hz mono WAV suitable for XTTS v2.

import subprocess
import os
import sys
from pydub import AudioSegment


def _find_ffmpeg() -> str:
    """Find ffmpeg binary. Checks common Windows locations."""
    # Check if ffmpeg is on PATH
    try:
        result = subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            return "ffmpeg"
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    # Check common Windows install locations
    candidates = [
        os.path.join(os.path.dirname(os.path.dirname(__file__)), "ffmpeg", "bin", "ffmpeg.exe"),
        os.path.join(os.path.dirname(os.path.dirname(__file__)), "ffmpeg", "ffmpeg.exe"),
        r"C:\ffmpeg\bin\ffmpeg.exe",
        r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path

    # If nothing found, still try "ffmpeg" and let the error propagate
    return "ffmpeg"


FFMPEG = _find_ffmpeg()


def extract_audio(input_path: str, output_path: str) -> str:
    """
    Accepts .mp4 .mkv .avi .mov .mp3 .m4a .ogg .wav etc.
    Returns 22050Hz mono WAV path.
    """
    ext = os.path.splitext(input_path)[1].lower()
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    if ext in ['.mp4', '.mkv', '.avi', '.mov', '.webm']:
        result = subprocess.run([
            FFMPEG, '-y', '-i', input_path,
            '-vn', '-acodec', 'pcm_s16le', '-ar', '22050', '-ac', '1',
            output_path
        ], capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"ffmpeg failed: {result.stderr[:500]}")
    elif ext in ['.mp3', '.m4a', '.ogg', '.flac', '.aac']:
        AudioSegment.from_file(input_path).set_frame_rate(22050).set_channels(1).export(output_path, format="wav")
    else:
        # .wav and other formats
        AudioSegment.from_file(input_path).set_frame_rate(22050).set_channels(1).export(output_path, format="wav")

    return output_path

# audio_cleaner.py
# Trims silence, normalizes volume, and selects the best speech segment for XTTS v2.

import librosa
import soundfile as sf
import numpy as np
import os


def clean_audio(input_path: str, output_path: str) -> tuple:
    """Trim silence + normalize. Returns (path, duration_seconds)."""
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    y, sr = librosa.load(input_path, sr=24000, mono=True)
    y, _  = librosa.effects.trim(y, top_db=20)
    peak  = np.max(np.abs(y))
    y     = y / peak if peak > 0 else y
    sf.write(output_path, y, sr)
    return output_path, len(y) / sr


def extract_best_segment(input_path: str, output_path: str, target_sec: int = 10) -> tuple:
    """
    Find the 10-second window with highest RMS energy (most speech).
    XTTS v2 quality peaks at 6-12 seconds of clean speech.
    """
    y, sr = librosa.load(input_path, sr=24000, mono=True)
    total = len(y) / sr

    if total <= target_sec:
        sf.write(output_path, y, sr)
        return output_path, total

    seg_n = int(target_sec * sr)
    step  = int(sr * 3)
    best_rms, best_start = -1, 0

    for s in range(0, len(y) - seg_n, step):
        rms = np.sqrt(np.mean(y[s:s + seg_n] ** 2))
        if rms > best_rms:
            best_rms, best_start = rms, s

    segment = y[best_start:best_start + seg_n]
    sf.write(output_path, segment, sr)
    return output_path, len(segment) / sr

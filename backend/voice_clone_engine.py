# voice_clone_engine.py
# RTX 4060 8GB optimized — CUDA + FP16 half precision
# Singleton: loaded once at startup, reused for all requests.

import os
import torch
import librosa


class VoiceCloneEngine:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._loaded = False
        return cls._instance

    def __init__(self):
        if self._loaded:
            return

        # Force NVIDIA GPU. Never use Intel integrated GPU for ML.
        if torch.cuda.is_available():
            # Pick NVIDIA GPU explicitly (index 0 should be RTX 4060 on most systems)
            # If Intel is GPU 0 and NVIDIA is GPU 1, change this to "cuda:1"
            self.device = "cuda:0"
            name   = torch.cuda.get_device_name(0)
            vram   = torch.cuda.get_device_properties(0).total_memory / 1024**3
            print(f"[engine] GPU: {name} ({vram:.1f} GB VRAM)")
            # If the above prints Intel instead of NVIDIA, change cuda:0 to cuda:1
        else:
            self.device = "cpu"
            print("[engine] WARNING: No CUDA GPU found. Falling back to CPU.")

        print("[engine] Loading XTTS v2 model (downloads ~2GB on first run)...")

        from TTS.api import TTS
        self.tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2")
        self.tts.to(self.device)

        # RTX 4060: Enable FP16 for ~30% speed boost and lower VRAM usage
        # DISABLED: Calling .half() manually causes Float/Half tensor mismatch 
        # during generation in this version of Coqui TTS.
        # if "cuda" in self.device:
        #     try:
        #         self.tts.synthesizer.tts_model.half()
        #         print("[engine] FP16 half-precision enabled for RTX 4060")
        #     except Exception:
        #         print("[engine] FP16 not available for this TTS version — using FP32")

        self._loaded = True
        print(f"[engine] XTTS v2 ready on {self.device}")

    def generate(self, text: str, ref_audio: str, language: str, output_path: str) -> tuple:
        """
        text      : Text to speak (Marathi / Hindi / English)
        ref_audio : Path to cleaned 6-28 sec reference WAV
        language  : 'mr' | 'hi' | 'en'
        Returns   : (output_path, duration_seconds)
        """
        if language not in ["mr", "hi", "en"]:
            raise ValueError(f"Language must be mr/hi/en, got: {language}")
        if not os.path.exists(ref_audio):
            raise FileNotFoundError(f"Reference audio not found: {ref_audio}")

        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

        # Free VRAM before generation (important on 8GB GPU)
        if "cuda" in self.device:
            torch.cuda.empty_cache()

        self.tts.tts_to_file(
            text=text,
            speaker_wav=ref_audio,
            language=language,
            file_path=output_path,
            temperature=0.75,         # Increases expressiveness, less robotic
        )

        y, sr = librosa.load(output_path, sr=None)
        return output_path, len(y) / sr


def get_engine() -> VoiceCloneEngine:
    """Get or create the singleton engine instance."""
    return VoiceCloneEngine()

# 🎙️ VoiceForge v2 — Full IDE Build Prompt
> Paste this entire prompt into Cursor / Windsurf / Replit AI. Follow every section in order.
> This is v2 with: real-time SSE progress, RTX 4060 GPU config, Voice Studio (open → type → generate → download), audio length guide.

---

## 📌 PROJECT OVERVIEW

Build **VoiceForge** — a full-stack AI Voice Cloning Web App.

Features:
- Upload any video or audio file → extracts + cleans voice automatically
- **Real-time step-by-step progress display** via Server-Sent Events (SSE)
- Generate speech from typed text in **Marathi, Hindi, English** in the cloned voice
- **Voice Studio** — open any saved profile → type text → generate → play → download instantly
- All generated audios **permanently saved** with full history per voice profile
- Optimized for **NVIDIA RTX 4060 8GB GPU** (CUDA + FP16 half-precision)

---

## 🖥️ GPU SETUP — DO THIS FIRST (RTX 4060 8GB)

### Your hardware:
- GPU 1: NVIDIA RTX 4060 8GB VRAM → USE THIS for XTTS v2
- GPU 2: Intel integrated 8GB → DO NOT use for ML (only NVIDIA CUDA)
- CPU: Intel i7 14th Gen
- RAM: 16GB

### Step 1 — Install CUDA Toolkit 12.1:
Download from: https://developer.nvidia.com/cuda-12-1-0-download-archive
(select Windows → x86_64 → your Windows version → exe local)

### Step 2 — Install PyTorch with CUDA:
```bash
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu121
```

### Step 3 — Verify GPU works:
```python
import torch
print(torch.cuda.is_available())         # Must print: True
print(torch.cuda.get_device_name(0))     # Must print: NVIDIA GeForce RTX 4060
print(torch.cuda.get_device_properties(0).total_memory // 1024**3)  # Must print: 8
```

### Expected performance on RTX 4060:
| Task                  | CPU only   | RTX 4060 GPU |
|-----------------------|------------|--------------|
| Load XTTS v2 model    | 60–90 sec  | 10–20 sec    |
| Generate 5 sec audio  | 30–60 sec  | 2–4 sec      |
| Generate 30 sec audio | 3–5 min    | 10–20 sec    |

---

## 🎙️ AUDIO LENGTH GUIDE — HOW LONG SHOULD THE SAMPLE BE?

XTTS v2 is zero-shot — no training needed, just a reference audio. Quality depends on length + cleanliness.

| Duration       | Quality         | Notes                                      |
|----------------|-----------------|--------------------------------------------|
| 3–5 seconds    | Poor            | Sounds robotic, barely cloned              |
| 6–12 seconds   | Acceptable      | Basic cloning, some artifacts              |
| 12–20 seconds  | Good            | Recommended minimum for daily use          |
| 20–30 seconds  | Excellent        | XTTS v2 sweet spot — best accuracy         |
| 30+ seconds    | Same as 30 sec  | XTTS v2 clips to ~28 sec internally        |

Audio quality rules (more important than length):
- No background music — critical
- No crowd noise — important
- Single speaker only — required
- Clear pronunciation — very important

The system auto-selects the highest speech-energy 28-second window from any longer file.

---

## 🗂️ PROJECT STRUCTURE

```
voiceforge/
├── backend/
│   ├── main.py               ← FastAPI + SSE progress endpoints
│   ├── audio_extractor.py    ← Extract audio from video/audio files
│   ├── audio_cleaner.py      ← Denoise, normalize, best segment
│   ├── voice_clone_engine.py ← XTTS v2 RTX 4060 CUDA engine
│   ├── supabase_client.py    ← Supabase DB + Storage
│   ├── progress_tracker.py   ← In-memory SSE state manager
│   ├── requirements.txt
│   └── .env
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── pages/
│   │   │   ├── Home.jsx          ← Landing page
│   │   │   ├── Dashboard.jsx     ← Voice library
│   │   │   ├── Upload.jsx        ← Upload + live progress
│   │   │   └── Studio.jsx        ← Type → Generate → Download
│   │   ├── components/
│   │   │   ├── ProgressTracker.jsx ← Real-time step checklist UI
│   │   │   └── AudioCard.jsx       ← Audio entry with download button
│   │   ├── lib/supabase.js
│   │   └── main.jsx
│   ├── index.html
│   ├── vite.config.js
│   ├── tailwind.config.js
│   └── .env
```

---

## 🔧 STEP 0 — INSTALLATIONS

### Install ffmpeg:
```bash
# Linux/Ubuntu
sudo apt update && sudo apt install ffmpeg -y
# Mac
brew install ffmpeg
# Windows: download from ffmpeg.org, add to PATH
```

### backend/requirements.txt:
```
fastapi
uvicorn[standard]
python-multipart
pydub
librosa
soundfile
numpy
supabase
python-dotenv
httpx
sse-starlette
TTS
```

NOTE: Do NOT add torch here. Install it manually with CUDA first (see GPU Setup above).

### Install backend:
```bash
cd backend
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate

# 1. CUDA PyTorch first
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu121

# 2. Everything else
pip install fastapi uvicorn[standard] python-multipart pydub librosa soundfile numpy supabase python-dotenv httpx sse-starlette

# 3. Coqui TTS last (downloads XTTS v2 ~2GB on first run)
pip install TTS
```

### Install frontend:
```bash
cd frontend
npm create vite@latest . -- --template react
npm install
npm install tailwindcss postcss autoprefixer
npm install @supabase/supabase-js axios react-router-dom react-dropzone lucide-react
npx tailwindcss init -p
```

---

## 🗄️ STEP 1 — SUPABASE SETUP

### 1A. Create project at supabase.com → name it voiceforge
Save: Project URL, anon key, service_role key

### 1B. Go to SQL Editor and run this SQL:
```sql
CREATE TABLE voice_profiles (
  id            UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  name          TEXT NOT NULL,
  original_file TEXT NOT NULL,
  clean_file    TEXT NOT NULL,
  duration_sec  FLOAT,
  sample_quality TEXT DEFAULT 'good',
  status        TEXT DEFAULT 'processing',
  created_at    TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE generation_history (
  id               UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  voice_profile_id UUID REFERENCES voice_profiles(id) ON DELETE CASCADE,
  input_text       TEXT NOT NULL,
  language         TEXT NOT NULL,
  output_file      TEXT NOT NULL,
  public_url       TEXT NOT NULL,
  duration_sec     FLOAT,
  label            TEXT,
  created_at       TIMESTAMPTZ DEFAULT NOW()
);

ALTER TABLE voice_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE generation_history ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Allow all" ON voice_profiles FOR ALL USING (true);
CREATE POLICY "Allow all" ON generation_history FOR ALL USING (true);
```

### 1C. Storage — create 3 buckets:
| Bucket            | Public? | Purpose                   |
|-------------------|---------|---------------------------|
| raw-uploads       | No      | Original uploaded files   |
| clean-samples     | No      | Cleaned reference audio   |
| generated-audio   | YES     | Generated speech outputs  |

Set max file size 500MB on each bucket.

### 1D. backend/.env:
```
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_KEY=your-service-role-key
```

### 1E. frontend/.env:
```
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-key
VITE_BACKEND_URL=http://localhost:8000
```

---

## 🐍 STEP 2 — ALL BACKEND FILES

---

### FILE: backend/progress_tracker.py

```python
# progress_tracker.py
# Manages real-time SSE progress state per upload/generation session.

import asyncio
import json
from typing import Dict, List
from dataclasses import dataclass, field


@dataclass
class Step:
    id:     str
    label:  str
    status: str = "pending"   # pending | active | done | error
    detail: str = ""


@dataclass
class Session:
    session_id:  str
    steps:       List[Step] = field(default_factory=list)
    result:      dict       = field(default_factory=dict)
    finished:    bool       = False
    error:       str        = ""
    subscribers: List[asyncio.Queue] = field(default_factory=list)


_sessions: Dict[str, Session] = {}


def create_session(session_id: str, step_defs: List[tuple]) -> Session:
    steps = [Step(id=s, label=l) for s, l in step_defs]
    s = Session(session_id=session_id, steps=steps)
    _sessions[session_id] = s
    return s


def get_session(session_id: str):
    return _sessions.get(session_id)


async def update_step(session_id: str, step_id: str, status: str, detail: str = ""):
    s = _sessions.get(session_id)
    if not s:
        return
    for step in s.steps:
        if step.id == step_id:
            step.status = status
            step.detail = detail
            break
    await _broadcast(s)


async def finish_session(session_id: str, result: dict):
    s = _sessions.get(session_id)
    if not s:
        return
    s.result   = result
    s.finished = True
    await _broadcast(s)


async def fail_session(session_id: str, error: str):
    s = _sessions.get(session_id)
    if not s:
        return
    s.error    = error
    s.finished = True
    await _broadcast(s)


async def _broadcast(s: Session):
    payload = json.dumps({
        "steps":    [{"id": x.id, "label": x.label, "status": x.status, "detail": x.detail} for x in s.steps],
        "finished": s.finished,
        "result":   s.result,
        "error":    s.error
    })
    for q in s.subscribers:
        await q.put(payload)


def subscribe(session_id: str) -> asyncio.Queue:
    s = _sessions.get(session_id)
    if not s:
        return None
    q = asyncio.Queue()
    s.subscribers.append(q)
    return q


def cleanup_session(session_id: str):
    _sessions.pop(session_id, None)
```

---

### FILE: backend/supabase_client.py

```python
# supabase_client.py
import os
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()
supabase: Client = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_SERVICE_KEY"))


def _quality_label(duration: float) -> str:
    if duration < 6:    return "poor"
    if duration < 12:   return "acceptable"
    if duration < 22:   return "good"
    return "excellent"


def create_voice_profile(name, original_file, clean_file, duration) -> dict:
    return supabase.table("voice_profiles").insert({
        "name": name, "original_file": original_file,
        "clean_file": clean_file, "duration_sec": duration,
        "sample_quality": _quality_label(duration), "status": "ready"
    }).execute().data[0]


def get_all_voice_profiles() -> list:
    return supabase.table("voice_profiles").select("*").order("created_at", desc=True).execute().data


def get_voice_profile(pid: str) -> dict:
    return supabase.table("voice_profiles").select("*").eq("id", pid).single().execute().data


def delete_voice_profile(pid: str):
    supabase.table("voice_profiles").delete().eq("id", pid).execute()


def log_generation(voice_profile_id, text, language, output_file, public_url, duration, label="") -> dict:
    return supabase.table("generation_history").insert({
        "voice_profile_id": voice_profile_id, "input_text": text,
        "language": language, "output_file": output_file,
        "public_url": public_url, "duration_sec": duration, "label": label
    }).execute().data[0]


def get_history_for_profile(pid: str) -> list:
    return supabase.table("generation_history").select("*").eq("voice_profile_id", pid).order("created_at", desc=True).execute().data


def delete_generation(gen_id: str):
    supabase.table("generation_history").delete().eq("id", gen_id).execute()


def upload_to_storage(bucket: str, path: str, local_path: str) -> str:
    with open(local_path, "rb") as f:
        supabase.storage.from_(bucket).upload(path, f.read(), {"upsert": "true"})
    return path


def download_from_storage(bucket: str, path: str, local_path: str):
    data = supabase.storage.from_(bucket).download(path)
    with open(local_path, "wb") as f:
        f.write(data)


def get_public_url(bucket: str, path: str) -> str:
    return supabase.storage.from_(bucket).get_public_url(path)
```

---

### FILE: backend/audio_extractor.py

```python
# audio_extractor.py
import subprocess, os
from pydub import AudioSegment


def extract_audio(input_path: str, output_path: str) -> str:
    """
    Accepts .mp4 .mkv .avi .mov .mp3 .m4a .ogg .wav
    Returns 22050Hz mono WAV path
    """
    ext = os.path.splitext(input_path)[1].lower()
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    if ext in ['.mp4', '.mkv', '.avi', '.mov', '.webm']:
        result = subprocess.run([
            'ffmpeg', '-y', '-i', input_path,
            '-vn', '-acodec', 'pcm_s16le', '-ar', '22050', '-ac', '1',
            output_path
        ], capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"ffmpeg failed: {result.stderr}")
    elif ext in ['.mp3', '.m4a', '.ogg', '.flac', '.aac']:
        AudioSegment.from_file(input_path).set_frame_rate(22050).set_channels(1).export(output_path, format="wav")
    else:
        AudioSegment.from_wav(input_path).set_frame_rate(22050).set_channels(1).export(output_path, format="wav")

    return output_path
```

---

### FILE: backend/audio_cleaner.py

```python
# audio_cleaner.py
import librosa, soundfile as sf, numpy as np, os


def clean_audio(input_path: str, output_path: str) -> tuple:
    """Trim silence + normalize. Returns (path, duration_seconds)."""
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    y, sr = librosa.load(input_path, sr=22050, mono=True)
    y, _  = librosa.effects.trim(y, top_db=20)
    peak  = np.max(np.abs(y))
    y     = y / peak if peak > 0 else y
    sf.write(output_path, y, sr)
    return output_path, len(y) / sr


def extract_best_segment(input_path: str, output_path: str, target_sec: int = 28) -> tuple:
    """
    Find the 28-second window with highest RMS energy (most speech).
    XTTS v2 quality peaks at 20-28 seconds of clean speech.
    """
    y, sr = librosa.load(input_path, sr=22050, mono=True)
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
```

---

### FILE: backend/voice_clone_engine.py

```python
# voice_clone_engine.py
# RTX 4060 8GB optimized — CUDA + FP16 half precision
import os, torch, librosa
from TTS.api import TTS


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
        self.tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2")
        self.tts.to(self.device)

        # RTX 4060: Enable FP16 for ~30% speed boost and lower VRAM usage
        if "cuda" in self.device:
            try:
                self.tts.synthesizer.tts_model.half()
                print("[engine] FP16 half-precision enabled for RTX 4060")
            except Exception:
                print("[engine] FP16 not available for this TTS version — using FP32")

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
            file_path=output_path
        )

        y, sr = librosa.load(output_path, sr=None)
        return output_path, len(y) / sr


# Singleton — imported everywhere, loaded only once at startup
engine = VoiceCloneEngine()
```

---

### FILE: backend/main.py

```python
# main.py — FastAPI backend with SSE real-time progress streaming
import os, uuid, asyncio
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sse_starlette.sse import EventSourceResponse
import progress_tracker as pt
from audio_extractor    import extract_audio
from audio_cleaner      import clean_audio, extract_best_segment
from voice_clone_engine import engine
from supabase_client    import (
    create_voice_profile, get_all_voice_profiles, get_voice_profile,
    delete_voice_profile, log_generation, get_history_for_profile,
    delete_generation, upload_to_storage, download_from_storage, get_public_url
)

app = FastAPI(title="VoiceForge API", version="2.0.0")
app.add_middleware(CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

TMP = "/tmp/voiceforge"
os.makedirs(TMP, exist_ok=True)

# Steps shown in the UI during upload processing
UPLOAD_STEPS = [
    ("save",       "Saving uploaded file"),
    ("extract",    "Extracting audio from file"),
    ("clean",      "Cleaning and normalizing audio"),
    ("segment",    "Selecting best 28-second voice segment"),
    ("upload_raw", "Uploading original file to cloud"),
    ("upload_cln", "Uploading clean sample to cloud"),
    ("db",         "Saving voice profile to database"),
]

# Steps shown during speech generation
GENERATE_STEPS = [
    ("fetch",     "Loading voice profile from database"),
    ("download",  "Downloading reference audio from cloud"),
    ("generate",  "Generating speech with XTTS v2 on GPU"),
    ("upload",    "Uploading generated audio to cloud"),
    ("log",       "Saving to generation history"),
]


# ── ENDPOINT 1: Start Upload ───────────────────────────────────
# POST /api/voice/upload/start
# Saves file, creates SSE session, launches background processing

@app.post("/api/voice/upload/start")
async def start_upload(file: UploadFile = File(...), name: str = Form(...)):
    session_id = str(uuid.uuid4())[:12]
    pt.create_session(session_id, UPLOAD_STEPS)
    file_bytes = await file.read()   # read before background task
    asyncio.create_task(_run_upload(session_id, file_bytes, file.filename, name))
    return {"session_id": session_id}


async def _run_upload(session_id: str, file_bytes: bytes, filename: str, name: str):
    ext        = os.path.splitext(filename)[1].lower()
    sid        = session_id[:8]
    raw_local  = f"{TMP}/{sid}_raw{ext}"
    ext_local  = f"{TMP}/{sid}_extracted.wav"
    cln_local  = f"{TMP}/{sid}_clean.wav"
    seg_local  = f"{TMP}/{sid}_sample.wav"

    try:
        # Step 1
        await pt.update_step(session_id, "save", "active", f"Saving {filename}...")
        with open(raw_local, "wb") as f:
            f.write(file_bytes)
        await pt.update_step(session_id, "save", "done", f"{len(file_bytes)//1024} KB saved")

        # Step 2
        await pt.update_step(session_id, "extract", "active", "Running ffmpeg audio extraction...")
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, extract_audio, raw_local, ext_local)
        await pt.update_step(session_id, "extract", "done", "Audio extracted successfully")

        # Step 3
        await pt.update_step(session_id, "clean", "active", "Removing silence, normalizing volume...")
        _, total_dur = await loop.run_in_executor(None, clean_audio, ext_local, cln_local)
        await pt.update_step(session_id, "clean", "done", f"Total audio duration: {total_dur:.1f} seconds")

        # Step 4
        await pt.update_step(session_id, "segment", "active", "Finding highest speech-energy window...")
        _, seg_dur = await loop.run_in_executor(None, extract_best_segment, cln_local, seg_local, 28)

        if seg_dur < 6:
            q_note = "Very short sample — quality may be limited"
        elif seg_dur < 12:
            q_note = "Short sample — acceptable quality"
        elif seg_dur < 22:
            q_note = "Good sample length"
        else:
            q_note = "Excellent sample — best cloning quality"

        await pt.update_step(session_id, "segment", "done", f"{seg_dur:.1f}s selected — {q_note}")

        # Step 5
        await pt.update_step(session_id, "upload_raw", "active", "Uploading to Supabase Storage...")
        raw_storage = f"{session_id}/raw_{filename}"
        await loop.run_in_executor(None, upload_to_storage, "raw-uploads", raw_storage, raw_local)
        await pt.update_step(session_id, "upload_raw", "done", "Original file stored")

        # Step 6
        await pt.update_step(session_id, "upload_cln", "active", "Uploading clean voice sample...")
        cln_storage = f"{session_id}/sample.wav"
        await loop.run_in_executor(None, upload_to_storage, "clean-samples", cln_storage, seg_local)
        await pt.update_step(session_id, "upload_cln", "done", "Voice sample stored in cloud")

        # Step 7
        await pt.update_step(session_id, "db", "active", "Creating voice profile record...")
        profile = create_voice_profile(name, raw_storage, cln_storage, seg_dur)
        await pt.update_step(session_id, "db", "done", f"Profile saved (ID: {profile['id'][:8]}...)")

        await pt.finish_session(session_id, {
            "profile_id":   profile["id"],
            "profile_name": profile["name"],
            "duration_sec": round(seg_dur, 2),
            "quality":      profile["sample_quality"]
        })

    except Exception as e:
        await pt.fail_session(session_id, str(e))
    finally:
        for f in [raw_local, ext_local, cln_local, seg_local]:
            if os.path.exists(f):
                os.remove(f)


# ── ENDPOINT 2: Start Generate ─────────────────────────────────
# POST /api/voice/generate/start

@app.post("/api/voice/generate/start")
async def start_generate(
    profile_id: str = Form(...),
    text:       str = Form(...),
    language:   str = Form(...),
    label:      str = Form("")
):
    session_id = str(uuid.uuid4())[:12]
    pt.create_session(session_id, GENERATE_STEPS)
    asyncio.create_task(_run_generate(session_id, profile_id, text, language, label))
    return {"session_id": session_id}


async def _run_generate(session_id, profile_id, text, language, label):
    sid       = session_id[:8]
    ref_local = f"{TMP}/{sid}_ref.wav"
    out_local = f"{TMP}/{sid}_out.wav"
    loop      = asyncio.get_event_loop()

    try:
        # Step 1
        await pt.update_step(session_id, "fetch", "active", "Looking up voice profile...")
        profile = get_voice_profile(profile_id)
        if not profile:
            raise ValueError("Voice profile not found")
        await pt.update_step(session_id, "fetch", "done",
            f"Loaded: {profile['name']} ({profile['sample_quality']} quality, {profile['duration_sec']:.1f}s)")

        # Step 2
        await pt.update_step(session_id, "download", "active", "Fetching reference audio from Supabase...")
        await loop.run_in_executor(None, download_from_storage, "clean-samples", profile["clean_file"], ref_local)
        await pt.update_step(session_id, "download", "done", "Reference audio downloaded")

        # Step 3
        lang_names = {"mr": "Marathi (मराठी)", "hi": "Hindi (हिंदी)", "en": "English"}
        await pt.update_step(session_id, "generate", "active",
            f"XTTS v2 generating {lang_names.get(language)} on RTX 4060 GPU...")
        _, duration = await loop.run_in_executor(None, engine.generate, text, ref_local, language, out_local)
        await pt.update_step(session_id, "generate", "done", f"Generated {duration:.1f} seconds of speech")

        # Step 4
        await pt.update_step(session_id, "upload", "active", "Uploading audio to cloud...")
        out_storage = f"outputs/{profile_id}/{session_id}.wav"
        await loop.run_in_executor(None, upload_to_storage, "generated-audio", out_storage, out_local)
        public_url = get_public_url("generated-audio", out_storage)
        await pt.update_step(session_id, "upload", "done", "Audio ready for playback and download")

        # Step 5
        await pt.update_step(session_id, "log", "active", "Saving to generation history...")
        record = log_generation(profile_id, text, language, out_storage, public_url, duration, label)
        await pt.update_step(session_id, "log", "done", "Saved to history")

        await pt.finish_session(session_id, {
            "audio_url":    public_url,
            "duration_sec": round(duration, 2),
            "gen_id":       record["id"],
            "language":     language
        })

    except Exception as e:
        await pt.fail_session(session_id, str(e))
    finally:
        for f in [ref_local, out_local]:
            if os.path.exists(f):
                os.remove(f)


# ── ENDPOINT 3: SSE Progress Stream ────────────────────────────
# GET /api/progress/{session_id}
# Frontend connects here via EventSource to receive live step updates

@app.get("/api/progress/{session_id}")
async def stream_progress(session_id: str):
    async def events():
        import json

        for _ in range(20):       # wait up to 2s for session creation
            s = pt.get_session(session_id)
            if s:
                break
            await asyncio.sleep(0.1)

        if not s:
            yield {"data": json.dumps({"error": "Session not found"})}
            return

        q = pt.subscribe(session_id)
        initial = {
            "steps":    [{"id": x.id, "label": x.label, "status": x.status, "detail": x.detail} for x in s.steps],
            "finished": s.finished, "result": s.result, "error": s.error
        }
        yield {"data": json.dumps(initial)}

        if s.finished:
            pt.cleanup_session(session_id)
            return

        while True:
            try:
                data = await asyncio.wait_for(q.get(), timeout=120.0)
                yield {"data": data}
                if json.loads(data).get("finished"):
                    pt.cleanup_session(session_id)
                    break
            except asyncio.TimeoutError:
                yield {"data": json.dumps({"heartbeat": True})}

    return EventSourceResponse(events())


# ── CRUD Endpoints ─────────────────────────────────────────────

@app.get("/api/voice/profiles")
async def list_profiles():
    return {"profiles": get_all_voice_profiles()}


@app.get("/api/voice/profiles/{pid}")
async def get_profile_detail(pid: str):
    profile = get_voice_profile(pid)
    if not profile:
        raise HTTPException(404, "Profile not found")
    return {"profile": profile, "history": get_history_for_profile(pid)}


@app.delete("/api/voice/profiles/{pid}")
async def remove_profile(pid: str):
    delete_voice_profile(pid)
    return {"status": "deleted"}


@app.delete("/api/voice/generation/{gen_id}")
async def remove_generation(gen_id: str):
    delete_generation(gen_id)
    return {"status": "deleted"}


@app.get("/")
async def health():
    import torch
    gpu = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU only"
    return {"status": "VoiceForge v2 running", "device": gpu}
```

---

## ⚛️ STEP 3 — ALL FRONTEND FILES

---

### FILE: frontend/src/lib/supabase.js
```javascript
import { createClient } from '@supabase/supabase-js'
export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_ANON_KEY
)
```

---

### FILE: frontend/src/components/ProgressTracker.jsx
```jsx
// Real-time step-by-step progress checklist
import { CheckCircle2, Circle, Loader2, XCircle } from 'lucide-react'

const ICONS = {
  pending: <Circle size={17} className="text-gray-600" />,
  active:  <Loader2 size={17} className="animate-spin text-violet-400" />,
  done:    <CheckCircle2 size={17} className="text-green-400" />,
  error:   <XCircle size={17} className="text-red-400" />,
}
const TEXT = {
  pending: "text-gray-500", active: "text-white",
  done: "text-green-300", error: "text-red-300"
}

export default function ProgressTracker({ steps = [], error = "", finished = false }) {
  if (!steps.length) return null
  return (
    <div className="bg-gray-900 border border-gray-800 rounded-2xl p-5 mt-4">
      <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-4">
        Processing Steps
      </p>
      <div className="space-y-3">
        {steps.map(step => (
          <div key={step.id} className="flex items-start gap-3">
            <div className="mt-0.5 shrink-0">{ICONS[step.status] || ICONS.pending}</div>
            <div className="flex-1 min-w-0">
              <p className={`text-sm font-medium ${TEXT[step.status] || TEXT.pending}`}>{step.label}</p>
              {step.detail && <p className="text-xs text-gray-500 mt-0.5">{step.detail}</p>}
            </div>
          </div>
        ))}
      </div>
      {error && (
        <div className="mt-4 bg-red-950 border border-red-800 rounded-xl px-4 py-3 text-red-400 text-sm">
          Error: {error}
        </div>
      )}
      {finished && !error && (
        <div className="mt-4 bg-green-950 border border-green-800 rounded-xl px-4 py-2 text-green-400 text-sm font-medium">
          All steps completed successfully
        </div>
      )}
    </div>
  )
}
```

---

### FILE: frontend/src/components/AudioCard.jsx
```jsx
// Single generated audio entry — play, download, delete
import { useState } from 'react'
import { Download, Trash2, Clock, Languages } from 'lucide-react'
import axios from 'axios'

const API = import.meta.env.VITE_BACKEND_URL
const LANG = { mr: 'Marathi', hi: 'Hindi', en: 'English' }

export default function AudioCard({ gen, onDelete }) {
  const [deleting, setDeleting] = useState(false)

  const handleDelete = async () => {
    if (!confirm("Remove this audio?")) return
    setDeleting(true)
    try {
      await axios.delete(`${API}/api/voice/generation/${gen.id}`)
      onDelete(gen.id)
    } catch (e) { alert("Delete failed"); }
    setDeleting(false)
  }

  const handleDownload = () => {
    const a = document.createElement('a')
    a.href = gen.public_url
    a.download = `voiceforge_${gen.id.slice(0,8)}.wav`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
  }

  return (
    <div className="bg-gray-800 rounded-xl p-4 border border-gray-700">
      <p className="text-sm text-gray-200 mb-2 line-clamp-2">{gen.input_text}</p>
      {gen.label && <p className="text-xs text-violet-400 mb-2 italic">{gen.label}</p>}
      <div className="flex items-center gap-4 text-xs text-gray-500 mb-3">
        <span className="flex items-center gap-1"><Languages size={11} /> {LANG[gen.language]}</span>
        <span className="flex items-center gap-1"><Clock size={11} /> {gen.duration_sec?.toFixed(1)}s</span>
        <span>{new Date(gen.created_at).toLocaleDateString()}</span>
      </div>
      <audio controls src={gen.public_url} className="w-full mb-3" style={{ height: 36 }} />
      <div className="flex gap-2">
        <button onClick={handleDownload}
          className="flex items-center gap-1.5 px-3 py-1.5 bg-violet-600 hover:bg-violet-500 rounded-lg text-xs font-medium transition">
          <Download size={13} /> Download WAV
        </button>
        <button onClick={handleDelete} disabled={deleting}
          className="flex items-center gap-1.5 px-3 py-1.5 bg-gray-700 hover:bg-red-900 rounded-lg text-xs text-gray-400 hover:text-red-400 transition">
          <Trash2 size={13} /> {deleting ? "Removing..." : "Delete"}
        </button>
      </div>
    </div>
  )
}
```

---

### FILE: frontend/src/pages/Upload.jsx
```jsx
// Upload page — file upload with live SSE progress tracking
import { useState, useCallback, useRef } from 'react'
import { useDropzone } from 'react-dropzone'
import { useNavigate } from 'react-router-dom'
import axios from 'axios'
import ProgressTracker from '../components/ProgressTracker'
import { Upload as UploadIcon, Info } from 'lucide-react'

const API = import.meta.env.VITE_BACKEND_URL

export default function Upload() {
  const navigate = useNavigate()
  const [file,        setFile]        = useState(null)
  const [name,        setName]        = useState("")
  const [uploading,   setUploading]   = useState(false)
  const [steps,       setSteps]       = useState([])
  const [finished,    setFinished]    = useState(false)
  const [error,       setError]       = useState("")
  const [result,      setResult]      = useState(null)
  const esRef = useRef(null)

  const onDrop = useCallback(f => setFile(f[0]), [])
  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop, accept: { 'audio/*': [], 'video/*': [] }, maxFiles: 1
  })

  const connectSSE = (sessionId) => {
    const es = new EventSource(`${API}/api/progress/${sessionId}`)
    esRef.current = es
    es.onmessage = (e) => {
      try {
        const d = JSON.parse(e.data)
        if (d.heartbeat) return
        if (d.steps)    setSteps(d.steps)
        if (d.error)    setError(d.error)
        if (d.finished) { setFinished(true); setResult(d.result || null); es.close(); setUploading(false); }
      } catch (err) { console.error(err) }
    }
    es.onerror = () => { setError("Connection error. Is the backend running?"); es.close(); setUploading(false) }
  }

  const handleUpload = async () => {
    if (!file || !name.trim()) { alert("Please select a file and enter a profile name."); return }
    setUploading(true); setSteps([]); setFinished(false); setError(""); setResult(null)
    const form = new FormData()
    form.append("file", file)
    form.append("name", name)
    try {
      const res = await axios.post(`${API}/api/voice/upload/start`, form)
      connectSSE(res.data.session_id)
    } catch (err) {
      setError(err.response?.data?.detail || err.message)
      setUploading(false)
    }
  }

  const QUALITY_COLORS = { poor: "text-red-400", acceptable: "text-yellow-400", good: "text-blue-400", excellent: "text-green-400" }

  return (
    <div className="max-w-xl mx-auto">
      <h1 className="text-2xl font-bold mb-2">Upload Voice Sample</h1>
      <p className="text-gray-500 text-sm mb-6">Upload a video or audio file. Processing happens in real-time.</p>

      {/* Audio length guide */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-4 mb-5">
        <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-3 flex items-center gap-1.5">
          <Info size={12} /> Audio Length Guide
        </p>
        <div className="grid grid-cols-4 gap-2 text-center text-xs">
          {[
            { r: "3–5s",  l: "Poor",       c: "text-red-400" },
            { r: "6–12s", l: "Acceptable", c: "text-yellow-400" },
            { r: "12–20s",l: "Good",       c: "text-blue-400" },
            { r: "20–30s",l: "Excellent",  c: "text-green-400" },
          ].map(t => (
            <div key={t.r} className="bg-gray-800 rounded-lg p-2">
              <p className={`font-semibold ${t.c}`}>{t.l}</p>
              <p className="text-gray-600">{t.r}</p>
            </div>
          ))}
        </div>
        <p className="text-xs text-gray-600 mt-2">No background music. Single speaker only. Longer = better quality.</p>
      </div>

      <input type="text" placeholder='Profile name (e.g. "Baba", "Aai", "Narrator")'
        value={name} onChange={e => setName(e.target.value)}
        className="w-full bg-gray-900 border border-gray-700 rounded-xl px-4 py-3 text-white mb-4 focus:outline-none focus:border-violet-500" />

      <div {...getRootProps()}
        className={`border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition mb-4
          ${isDragActive ? 'border-violet-400 bg-violet-900/20' : 'border-gray-700 hover:border-gray-500'}`}>
        <input {...getInputProps()} />
        <UploadIcon size={32} className="mx-auto text-gray-600 mb-3" />
        {file
          ? <p className="text-green-400 font-medium">{file.name} ({(file.size/1024/1024).toFixed(1)} MB)</p>
          : <p className="text-gray-500">Drag & drop video or audio, or click to browse</p>}
        <p className="text-gray-700 text-xs mt-2">.mp4 · .mkv · .avi · .mp3 · .wav · .m4a · .ogg</p>
      </div>

      <button onClick={handleUpload} disabled={uploading && !finished}
        className="w-full bg-violet-600 hover:bg-violet-500 disabled:opacity-60 py-3 rounded-xl font-semibold transition">
        {uploading && !finished ? "Processing..." : "Upload & Process Voice"}
      </button>

      <ProgressTracker steps={steps} error={error} finished={finished} />

      {finished && result && (
        <div className="mt-4 bg-violet-950 border border-violet-700 rounded-2xl p-5 text-center">
          <p className="text-green-400 font-bold text-lg mb-1">Voice is ready!</p>
          <p className="text-gray-400 text-sm mb-3">
            Sample: {result.duration_sec}s ·
            Quality: <span className={`capitalize font-medium ${QUALITY_COLORS[result.quality]}`}>{result.quality}</span>
          </p>
          <button onClick={() => navigate(`/studio/${result.profile_id}`)}
            className="bg-violet-600 hover:bg-violet-500 px-6 py-2 rounded-xl font-semibold transition">
            Open Voice Studio →
          </button>
        </div>
      )}
    </div>
  )
}
```

---

### FILE: frontend/src/pages/Studio.jsx
```jsx
// Voice Studio — the main workspace: select saved voice, type text, generate, play, download
import { useState, useEffect, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import axios from 'axios'
import ProgressTracker from '../components/ProgressTracker'
import AudioCard from '../components/AudioCard'
import { Mic, ArrowLeft, Loader2, Zap } from 'lucide-react'

const API = import.meta.env.VITE_BACKEND_URL
const LANGUAGES = [
  { code: 'mr', label: 'मराठी', sub: 'Marathi' },
  { code: 'hi', label: 'हिंदी', sub: 'Hindi' },
  { code: 'en', label: 'English', sub: 'English' },
]
const PLACEHOLDERS = {
  mr: 'येथे मराठी मजकूर लिहा... उदा. नमस्कार, मी रोज सकाळी उठतो.',
  hi: 'यहाँ हिंदी में लिखें... जैसे नमस्ते, मैं हर रोज सुबह उठता हूँ।',
  en: 'Type your English text here...',
}
const QUALITY_COLOR = { poor: 'text-red-400', acceptable: 'text-yellow-400', good: 'text-blue-400', excellent: 'text-green-400' }

export default function Studio() {
  const { profileId } = useParams()
  const navigate      = useNavigate()
  const [profile,   setProfile]   = useState(null)
  const [history,   setHistory]   = useState([])
  const [loading,   setLoading]   = useState(true)
  const [text,      setText]      = useState("")
  const [language,  setLanguage]  = useState("mr")
  const [label,     setLabel]     = useState("")
  const [generating,setGenerating]= useState(false)
  const [steps,     setSteps]     = useState([])
  const [finished,  setFinished]  = useState(false)
  const [genError,  setGenError]  = useState("")
  const [latest,    setLatest]    = useState(null)
  const esRef = useRef(null)

  useEffect(() => {
    axios.get(`${API}/api/voice/profiles/${profileId}`)
      .then(r => { setProfile(r.data.profile); setHistory(r.data.history) })
      .catch(() => { alert("Profile not found"); navigate('/dashboard') })
      .finally(() => setLoading(false))
  }, [profileId])

  const connectSSE = (sessionId) => {
    const es = new EventSource(`${API}/api/progress/${sessionId}`)
    esRef.current = es
    es.onmessage = (e) => {
      try {
        const d = JSON.parse(e.data)
        if (d.heartbeat) return
        if (d.steps) setSteps(d.steps)
        if (d.error) setGenError(d.error)
        if (d.finished) {
          setFinished(true)
          if (d.result?.audio_url) {
            const entry = { id: d.result.gen_id, input_text: text, language,
              public_url: d.result.audio_url, duration_sec: d.result.duration_sec,
              created_at: new Date().toISOString() }
            setLatest(entry)
            setHistory(prev => [entry, ...prev])
          }
          es.close(); setGenerating(false)
        }
      } catch (err) { console.error(err) }
    }
    es.onerror = () => { setGenError("Connection lost."); es.close(); setGenerating(false) }
  }

  const handleGenerate = async () => {
    if (!text.trim()) { alert("Please enter some text."); return }
    setGenerating(true); setSteps([]); setFinished(false); setGenError(""); setLatest(null)
    const form = new FormData()
    form.append("profile_id", profileId)
    form.append("text", text)
    form.append("language", language)
    form.append("label", label)
    try {
      const res = await axios.post(`${API}/api/voice/generate/start`, form)
      connectSSE(res.data.session_id)
    } catch (err) { setGenError(err.response?.data?.detail || err.message); setGenerating(false) }
  }

  if (loading) return <div className="text-center mt-20"><Loader2 className="animate-spin mx-auto text-violet-400" /></div>

  return (
    <div className="max-w-2xl mx-auto">
      <button onClick={() => navigate('/dashboard')}
        className="flex items-center gap-2 text-gray-500 hover:text-white text-sm mb-6 transition">
        <ArrowLeft size={15} /> Back to Library
      </button>

      <div className="flex items-center gap-4 mb-8">
        <div className="bg-violet-600/20 p-3 rounded-xl"><Mic size={24} className="text-violet-400" /></div>
        <div>
          <h1 className="text-2xl font-bold">{profile.name}</h1>
          <p className="text-gray-500 text-sm">
            {profile.duration_sec?.toFixed(1)}s sample ·
            <span className={`ml-1 capitalize font-medium ${QUALITY_COLOR[profile.sample_quality]}`}>
              {profile.sample_quality} quality
            </span> · {history.length} generations
          </p>
        </div>
      </div>

      {/* Generator */}
      <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6 mb-8">
        {/* Language tabs */}
        <div className="flex gap-2 mb-4">
          {LANGUAGES.map(l => (
            <button key={l.code} onClick={() => setLanguage(l.code)}
              className={`flex-1 py-2 rounded-xl text-sm font-semibold transition border
                ${language === l.code ? 'bg-violet-600 border-violet-500 text-white' : 'bg-gray-800 border-gray-700 text-gray-400 hover:text-white'}`}>
              <div>{l.label}</div><div className="text-xs opacity-60">{l.sub}</div>
            </button>
          ))}
        </div>

        <textarea rows={5} placeholder={PLACEHOLDERS[language]} value={text}
          onChange={e => setText(e.target.value)}
          className="w-full bg-gray-800 border border-gray-700 rounded-xl px-4 py-3 text-white resize-none focus:outline-none focus:border-violet-500 text-sm" />
        <p className="text-xs text-gray-600 mt-1 text-right">{text.length} characters</p>

        <input type="text" placeholder='Optional label (e.g. "Chapter 1 intro")'
          value={label} onChange={e => setLabel(e.target.value)}
          className="w-full bg-gray-800 border border-gray-700 rounded-xl px-4 py-2 text-sm text-white mt-3 focus:outline-none focus:border-violet-500" />

        <button onClick={handleGenerate} disabled={generating}
          className="mt-4 w-full bg-green-600 hover:bg-green-500 disabled:opacity-60 py-3 rounded-xl font-semibold transition flex items-center justify-center gap-2">
          {generating ? <><Loader2 size={17} className="animate-spin" /> Generating...</>
                      : <><Zap size={17} /> Generate Cloned Voice</>}
        </button>

        <ProgressTracker steps={steps} error={genError} finished={finished} />

        {latest && (
          <div className="mt-4 bg-green-950 border border-green-800 rounded-xl p-4">
            <p className="text-green-400 font-semibold text-sm mb-3">Latest Output Ready</p>
            <AudioCard gen={latest} onDelete={(id) => setHistory(prev => prev.filter(h => h.id !== id))} />
          </div>
        )}
      </div>

      {/* Saved History */}
      <div>
        <h2 className="text-lg font-bold mb-4">
          Generation History <span className="text-gray-500 font-normal text-sm">({history.length} saved)</span>
        </h2>
        {history.length === 0 ? (
          <div className="text-center py-10 text-gray-600 bg-gray-900 rounded-2xl border border-gray-800">
            <Mic size={36} className="mx-auto mb-3 opacity-20" />
            <p>No generations yet. Type some text above and click Generate.</p>
          </div>
        ) : (
          <div className="space-y-3">
            {history.map(gen => (
              <AudioCard key={gen.id} gen={gen}
                onDelete={(id) => setHistory(prev => prev.filter(h => h.id !== id))} />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
```

---

### FILE: frontend/src/pages/Dashboard.jsx
```jsx
import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import axios from 'axios'
import { Mic, Trash2, ExternalLink, Plus } from 'lucide-react'

const API = import.meta.env.VITE_BACKEND_URL
const QS = {
  poor:       "bg-red-950 border-red-800 text-red-400",
  acceptable: "bg-yellow-950 border-yellow-800 text-yellow-400",
  good:       "bg-blue-950 border-blue-800 text-blue-400",
  excellent:  "bg-green-950 border-green-800 text-green-400",
}

export default function Dashboard() {
  const [profiles, setProfiles] = useState([])
  const [loading,  setLoading]  = useState(true)
  const navigate = useNavigate()

  useEffect(() => {
    axios.get(`${API}/api/voice/profiles`)
      .then(r => setProfiles(r.data.profiles))
      .finally(() => setLoading(false))
  }, [])

  const handleDelete = async (id, e) => {
    e.stopPropagation()
    if (!confirm("Delete this voice profile and all its generated audios?")) return
    await axios.delete(`${API}/api/voice/profiles/${id}`)
    setProfiles(prev => prev.filter(p => p.id !== id))
  }

  if (loading) return <p className="text-gray-500 text-center mt-20">Loading...</p>

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Voice Library</h1>
        <button onClick={() => navigate('/upload')}
          className="flex items-center gap-2 bg-violet-600 hover:bg-violet-500 px-4 py-2 rounded-xl text-sm font-semibold transition">
          <Plus size={15} /> Add New Voice
        </button>
      </div>

      {profiles.length === 0 ? (
        <div className="text-center py-20 text-gray-600 bg-gray-900 rounded-2xl border border-gray-800">
          <Mic size={48} className="mx-auto mb-4 opacity-20" />
          <p className="mb-2">No voice profiles yet</p>
          <button onClick={() => navigate('/upload')} className="text-violet-400 hover:underline text-sm">
            Upload your first voice →
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {profiles.map(p => (
            <div key={p.id} onClick={() => navigate(`/studio/${p.id}`)}
              className="bg-gray-900 border border-gray-800 hover:border-violet-700 rounded-2xl p-5 cursor-pointer transition group">
              <div className="flex items-start justify-between mb-3">
                <div className="flex items-center gap-3">
                  <div className="bg-violet-600/20 p-2.5 rounded-xl"><Mic size={20} className="text-violet-400" /></div>
                  <div>
                    <p className="font-semibold">{p.name}</p>
                    <p className="text-xs text-gray-500">{new Date(p.created_at).toLocaleDateString()}</p>
                  </div>
                </div>
                <button onClick={e => handleDelete(p.id, e)} className="text-gray-700 hover:text-red-400 transition p-1">
                  <Trash2 size={15} />
                </button>
              </div>
              <div className="flex items-center gap-3">
                <span className={`text-xs px-2 py-1 rounded-full border font-medium capitalize ${QS[p.sample_quality] || QS.good}`}>
                  {p.sample_quality} quality
                </span>
                <span className="text-xs text-gray-500">{p.duration_sec?.toFixed(1)}s</span>
              </div>
              <p className="text-violet-400 text-xs mt-3 flex items-center gap-1 group-hover:text-violet-300 transition">
                <ExternalLink size={11} /> Open Voice Studio
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
```

---

### FILE: frontend/src/pages/Home.jsx
```jsx
import { useNavigate } from 'react-router-dom'
import { Upload, Zap, Languages, FolderOpen } from 'lucide-react'

export default function Home() {
  const navigate = useNavigate()
  const features = [
    { icon: <Upload size={22}/>, title: "Upload Any Format", desc: ".mp4 .mkv .mp3 .wav — video or audio" },
    { icon: <Zap size={22}/>, title: "RTX 4060 GPU", desc: "2–5 second generation on NVIDIA CUDA" },
    { icon: <Languages size={22}/>, title: "3 Languages", desc: "मराठी · हिंदी · English in one cloned voice" },
    { icon: <FolderOpen size={22}/>, title: "Voice Library", desc: "All voices saved. Open any time. Download anything." },
  ]
  return (
    <div className="text-center">
      <h1 className="text-5xl font-bold mb-4">Clone Any Voice.<br/>
        <span className="text-violet-400">Speak Any Language.</span>
      </h1>
      <p className="text-gray-500 mb-8 max-w-xl mx-auto">
        Upload a voice sample — see every processing step live — then generate speech
        in Marathi, Hindi, or English. All outputs saved permanently.
      </p>
      <div className="flex gap-3 justify-center mb-16">
        <button onClick={() => navigate('/upload')}
          className="bg-violet-600 hover:bg-violet-500 px-7 py-3 rounded-xl font-semibold transition">
          Upload a Voice →
        </button>
        <button onClick={() => navigate('/dashboard')}
          className="bg-gray-800 hover:bg-gray-700 px-7 py-3 rounded-xl font-semibold transition">
          My Voice Library
        </button>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {features.map((f, i) => (
          <div key={i} className="bg-gray-900 border border-gray-800 rounded-xl p-5 text-left">
            <div className="text-violet-400 mb-3">{f.icon}</div>
            <h3 className="font-semibold text-sm mb-1">{f.title}</h3>
            <p className="text-gray-600 text-xs">{f.desc}</p>
          </div>
        ))}
      </div>
    </div>
  )
}
```

---

### FILE: frontend/src/App.jsx
```jsx
import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import Home from './pages/Home'
import Dashboard from './pages/Dashboard'
import Upload from './pages/Upload'
import Studio from './pages/Studio'
import { Mic } from 'lucide-react'

export default function App() {
  const link = ({ isActive }) =>
    isActive ? "text-violet-400 text-sm font-medium" : "text-gray-500 hover:text-white text-sm transition"
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-gray-950 text-white">
        <nav className="border-b border-gray-800 px-6 py-4 flex items-center gap-8">
          <div className="flex items-center gap-2 text-violet-400 font-bold text-lg">
            <Mic size={20} /> VoiceForge
          </div>
          <NavLink to="/"          className={link}>Home</NavLink>
          <NavLink to="/dashboard" className={link}>Library</NavLink>
          <NavLink to="/upload"    className={link}>Upload Voice</NavLink>
        </nav>
        <main className="max-w-5xl mx-auto px-4 py-10">
          <Routes>
            <Route path="/"                   element={<Home />} />
            <Route path="/dashboard"          element={<Dashboard />} />
            <Route path="/upload"             element={<Upload />} />
            <Route path="/studio/:profileId"  element={<Studio />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  )
}
```

### FILE: frontend/src/main.jsx
```jsx
import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import './index.css'
ReactDOM.createRoot(document.getElementById('root')).render(<App />)
```

### FILE: frontend/src/index.css
```css
@tailwind base;
@tailwind components;
@tailwind utilities;
body { background: #030712; }
```

### FILE: frontend/tailwind.config.js
```js
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: { extend: {} },
  plugins: [],
}
```

---

## 🚀 STEP 4 — RUN THE PROJECT

### Terminal 1 — Backend:
```bash
cd backend
source venv/bin/activate    # Windows: venv\Scripts\activate
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Expected first-run output:
```
[engine] GPU: NVIDIA GeForce RTX 4060 (8.0 GB VRAM)
[engine] Loading XTTS v2 model (downloads ~2GB on first run)...
[engine] FP16 half-precision enabled for RTX 4060
[engine] XTTS v2 ready on cuda:0
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### Terminal 2 — Frontend:
```bash
cd frontend
npm run dev
```
Opens at http://localhost:5173

---

## ✅ STEP 5 — COMPLETE USER FLOW

```
1.  Open http://localhost:5173
2.  Click "Upload Voice" in navbar
3.  Enter profile name: "Baba" / "Aai" / any name
4.  Drop in a video or audio file
5.  Click Upload — watch LIVE:
      [active spinner] Saving uploaded file
        → [green check] Saved (12,400 KB)
      [active spinner] Extracting audio from file
        → [green check] Audio extracted successfully
      [active spinner] Cleaning and normalizing audio
        → [green check] Total audio duration: 94.3 seconds
      [active spinner] Selecting best 28-second voice segment
        → [green check] 28.0s selected — Excellent sample length
      [active spinner] Uploading original file to cloud
        → [green check] Original file stored
      [active spinner] Uploading clean sample to cloud
        → [green check] Voice sample stored in cloud
      [active spinner] Saving voice profile to database
        → [green check] Profile saved
      ✅ All steps completed successfully

6.  Click "Open Voice Studio →"
7.  Pick language tab: मराठी / हिंदी / English
8.  Type your text
9.  Add optional label (e.g. "Chapter 1")
10. Click "Generate Cloned Voice" — watch LIVE:
      [active spinner] Loading voice profile from database
      [active spinner] Downloading reference audio from cloud
      [active spinner] Generating speech with XTTS v2 on GPU
      [active spinner] Uploading generated audio to cloud
      [active spinner] Saving to generation history
      ✅ All steps completed successfully

11. Audio appears at top — play it
12. Click "Download WAV" to save it
13. All previous generations listed below — each has play + download + delete
14. Go to "Library" → all voice profiles listed
15. Click any profile card → opens Studio instantly
```

---

## 🔐 STEP 6 — ENV FILES + GITIGNORE

**backend/.env:**
```
SUPABASE_URL=https://xxxx.supabase.co
SUPABASE_SERVICE_KEY=eyJhbGci...
```

**frontend/.env:**
```
VITE_SUPABASE_URL=https://xxxx.supabase.co
VITE_SUPABASE_ANON_KEY=eyJhbGci...
VITE_BACKEND_URL=http://localhost:8000
```

**.gitignore (root level):**
```
backend/.env
frontend/.env
backend/venv/
node_modules/
__pycache__/
*.pyc
/tmp/voiceforge/
```

---

## ⚠️ IMPORTANT NOTES FOR THE IDE

1. Install PyTorch with CUDA BEFORE TTS — the order matters
2. If torch.cuda.get_device_name(0) prints Intel instead of NVIDIA, change "cuda:0" to "cuda:1" in voice_clone_engine.py
3. RTX 4060 uses ~4.5GB VRAM for XTTS v2 — leaves ~3.5GB free
4. FP16 half-precision is enabled for RTX 4060 — ~30% speed boost
5. torch.cuda.empty_cache() runs before each generation to prevent VRAM buildup
6. SSE (Server-Sent Events) requires sse-starlette package on backend
7. Frontend uses EventSource API (built into browsers) — no extra library needed
8. generated-audio Supabase bucket MUST be public for direct audio playback URLs to work
9. On Windows replace /tmp/voiceforge with C:/tmp/voiceforge in main.py
10. XTTS v2 model is cached in ~/.local/share/tts/ after first download — never re-downloaded
11. Supabase service_role key is ONLY in backend — anon key only in frontend
12. All temporary files in /tmp/voiceforge are deleted after each operation automatically

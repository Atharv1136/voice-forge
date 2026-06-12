# main.py — FastAPI backend with SSE real-time progress streaming
# Adapted for existing frontend schema and Windows paths.

import os
import sys
import uuid
import asyncio
import json
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sse_starlette.sse import EventSourceResponse

import progress_tracker as pt
from audio_extractor   import extract_audio
from audio_cleaner     import clean_audio, extract_best_segment
from supabase_client   import (
    create_voice_profile, get_all_voice_profiles, get_voice_profile,
    delete_voice_profile, log_generation, get_history_for_profile,
    delete_generation, upload_to_storage, download_from_storage, get_public_url
)

# ── App Setup ──────────────────────────────────────────────────
app = FastAPI(title="VoiceForge API", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "http://localhost:4173",
        "http://127.0.0.1:5173",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Windows-safe temp directory
TMP = os.path.join(os.environ.get("TEMP", "C:/tmp"), "voiceforge")
os.makedirs(TMP, exist_ok=True)

# Language mapping: frontend keys → XTTS v2 codes
LANG_MAP = {"marathi": "mr", "hindi": "hi", "english": "en", "mr": "mr", "hi": "hi", "en": "en"}

# Accent color palette (same as frontend)
PALETTE = ["#7C3AED", "#9F5CFF", "#00D4FF", "#FF8C42", "#22D3EE", "#A78BFA", "#F472B6", "#34D399"]


def _accent_for(seed: str) -> str:
    h = 0
    for ch in seed:
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    return PALETTE[h % len(PALETTE)]


# ── Lazy engine loading ────────────────────────────────────────
# We don't import the engine at module level to avoid blocking startup.
# The engine is loaded on-demand when the first generation is requested.
_engine = None


def _get_engine():
    global _engine
    if _engine is None:
        from voice_clone_engine import get_engine
        _engine = get_engine()
    return _engine


# Steps shown in the UI during upload processing
UPLOAD_STEPS = [
    ("save",       "Saving uploaded file"),
    ("extract",    "Extracting audio from file"),
    ("clean",      "Cleaning and normalizing audio"),
    ("segment",    "Selecting best 10-second voice segment"),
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

@app.post("/api/voice/upload/start")
async def start_upload(
    file: UploadFile = File(...),
    name: str = Form(...),
    user_id: str = Form(...),
):
    session_id = str(uuid.uuid4())[:12]
    pt.create_session(session_id, UPLOAD_STEPS)
    file_bytes = await file.read()
    asyncio.create_task(_run_upload(session_id, file_bytes, file.filename, name, user_id))
    return {"session_id": session_id}


async def _run_upload(session_id: str, file_bytes: bytes, filename: str, name: str, user_id: str):
    ext        = os.path.splitext(filename)[1].lower()
    sid        = session_id[:8]
    raw_local  = os.path.join(TMP, f"{sid}_raw{ext}")
    ext_local  = os.path.join(TMP, f"{sid}_extracted.wav")
    cln_local  = os.path.join(TMP, f"{sid}_clean.wav")
    seg_local  = os.path.join(TMP, f"{sid}_sample.wav")

    try:
        # Step 1 — Save
        await pt.update_step(session_id, "save", "active", f"Saving {filename}...")
        with open(raw_local, "wb") as f:
            f.write(file_bytes)
        size_kb = len(file_bytes) // 1024
        await pt.update_step(session_id, "save", "done", f"{size_kb:,} KB saved")

        # Step 2 — Extract
        await pt.update_step(session_id, "extract", "active", "Running ffmpeg audio extraction...")
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, extract_audio, raw_local, ext_local)
        await pt.update_step(session_id, "extract", "done", "Audio extracted successfully")

        # Step 3 — Clean
        await pt.update_step(session_id, "clean", "active", "Removing silence, normalizing volume...")
        _, total_dur = await loop.run_in_executor(None, clean_audio, ext_local, cln_local)
        await pt.update_step(session_id, "clean", "done", f"Total audio duration: {total_dur:.1f} seconds")

        # Step 4 — Best Segment
        await pt.update_step(session_id, "segment", "active", "Finding highest speech-energy window...")
        _, seg_dur = await loop.run_in_executor(None, extract_best_segment, cln_local, seg_local, 10)

        if seg_dur < 4:
            q_note = "Very short sample — quality may be limited"
        elif seg_dur < 8:
            q_note = "Short sample — acceptable quality"
        elif seg_dur < 20:
            q_note = "Good sample length"
        else:
            q_note = "Excellent sample — best cloning quality"
        await pt.update_step(session_id, "segment", "done", f"{seg_dur:.1f}s selected — {q_note}")

        # Step 5 — Upload Raw
        await pt.update_step(session_id, "upload_raw", "active", "Uploading to Supabase Storage...")
        raw_storage = f"{session_id}/raw_{filename}"
        await loop.run_in_executor(None, upload_to_storage, "raw-uploads", raw_storage, raw_local)
        raw_url = get_public_url("raw-uploads", raw_storage)
        await pt.update_step(session_id, "upload_raw", "done", "Original file stored")

        # Step 6 — Upload Clean
        await pt.update_step(session_id, "upload_cln", "active", "Uploading clean voice sample...")
        cln_storage = f"{session_id}/sample.wav"
        await loop.run_in_executor(None, upload_to_storage, "clean-samples", cln_storage, seg_local)
        sample_url = get_public_url("clean-samples", cln_storage)
        await pt.update_step(session_id, "upload_cln", "done", "Voice sample stored in cloud")

        # Step 7 — Save to DB
        await pt.update_step(session_id, "db", "active", "Creating voice profile record...")
        accent = _accent_for(name)
        profile = create_voice_profile(
            user_id=user_id,
            name=name,
            accent_color=accent,
            sample_url=sample_url,
            original_file_url=raw_url,
            duration=seg_dur,
        )
        await pt.update_step(session_id, "db", "done", f"Profile saved (ID: {profile['id'][:8]}...)")

        await pt.finish_session(session_id, {
            "profile_id":   profile["id"],
            "profile_name": profile["name"],
            "duration_sec": round(seg_dur, 2),
            "quality":      profile["quality"],
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        await pt.fail_session(session_id, str(e))
    finally:
        for f in [raw_local, ext_local, cln_local, seg_local]:
            try:
                if os.path.exists(f):
                    os.remove(f)
            except OSError:
                pass


# ── ENDPOINT 2: Start Generate ─────────────────────────────────

@app.post("/api/voice/generate/start")
async def start_generate(
    profile_id: str = Form(...),
    text:       str = Form(...),
    language:   str = Form(...),
    user_id:    str = Form(...),
    label:      str = Form(""),
):
    session_id = str(uuid.uuid4())[:12]
    pt.create_session(session_id, GENERATE_STEPS)
    asyncio.create_task(_run_generate(session_id, profile_id, text, language, label, user_id))
    return {"session_id": session_id}


async def _run_generate(session_id, profile_id, text, language, label, user_id):
    sid       = session_id[:8]
    ref_local = os.path.join(TMP, f"{sid}_ref.wav")
    out_local = os.path.join(TMP, f"{sid}_out.wav")
    loop      = asyncio.get_event_loop()

    # Map frontend language keys to XTTS v2 codes
    xtts_lang = LANG_MAP.get(language, language)

    try:
        # Step 1 — Fetch Profile
        await pt.update_step(session_id, "fetch", "active", "Looking up voice profile...")
        profile = await loop.run_in_executor(None, get_voice_profile, profile_id)
        if not profile:
            raise ValueError("Voice profile not found")
        quality = profile.get("quality", "good")
        duration = float(profile.get("sample_duration_seconds", 0))
        await pt.update_step(session_id, "fetch", "done",
            f"Loaded: {profile['name']} ({quality} quality, {duration:.1f}s)")

        # Step 2 — Download Reference
        await pt.update_step(session_id, "download", "active", "Fetching reference audio from Supabase...")

        # Extract storage path from sample_url
        sample_url = profile.get("sample_url", "")
        if sample_url:
            # URL like https://xxx.supabase.co/storage/v1/object/public/clean-samples/abc123/sample.wav
            # We need the path after the bucket name: "abc123/sample.wav"
            parts = sample_url.split("/clean-samples/")
            if len(parts) > 1:
                storage_path = parts[1]
            else:
                storage_path = profile.get("clean_file", f"{profile_id}/sample.wav")
        else:
            storage_path = f"{profile_id}/sample.wav"

        await loop.run_in_executor(None, download_from_storage, "clean-samples", storage_path, ref_local)
        await pt.update_step(session_id, "download", "done", "Reference audio downloaded")

        # Step 3 — Generate
        lang_names = {"mr": "Marathi (मराठी)", "hi": "Hindi (हिंदी)", "en": "English"}
        await pt.update_step(session_id, "generate", "active",
            f"XTTS v2 generating {lang_names.get(xtts_lang, xtts_lang)} on GPU...")

        engine = _get_engine()
        _, gen_duration = await loop.run_in_executor(None, engine.generate, text, ref_local, xtts_lang, out_local)
        await pt.update_step(session_id, "generate", "done", f"Generated {gen_duration:.1f} seconds of speech")

        # Step 4 — Upload
        await pt.update_step(session_id, "upload", "active", "Uploading audio to cloud...")
        out_storage = f"outputs/{profile_id}/{session_id}.wav"
        await loop.run_in_executor(None, upload_to_storage, "generated-audio", out_storage, out_local)
        public_url = get_public_url("generated-audio", out_storage)
        await pt.update_step(session_id, "upload", "done", "Audio ready for playback and download")

        # Step 5 — Log
        await pt.update_step(session_id, "log", "active", "Saving to generation history...")
        record = log_generation(
            user_id=user_id,
            profile_id=profile_id,
            text=text,
            language=language,  # Store frontend language key as-is
            audio_url=public_url,
            duration=gen_duration,
            label=label,
        )
        await pt.update_step(session_id, "log", "done", "Saved to history")

        await pt.finish_session(session_id, {
            "audio_url":    public_url,
            "duration_sec": round(gen_duration, 2),
            "gen_id":       record["id"],
            "language":     language,
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        await pt.fail_session(session_id, str(e))
    finally:
        for f in [ref_local, out_local]:
            try:
                if os.path.exists(f):
                    os.remove(f)
            except OSError:
                pass


# ── ENDPOINT 3: SSE Progress Stream ────────────────────────────

@app.get("/api/progress/{session_id}")
async def stream_progress(session_id: str):
    async def events():
        # Wait up to 2s for session creation
        s = None
        for _ in range(20):
            s = pt.get_session(session_id)
            if s:
                break
            await asyncio.sleep(0.1)

        if not s:
            yield {"data": json.dumps({"error": "Session not found"})}
            return

        q = pt.subscribe(session_id)

        # Send initial state
        initial = {
            "steps":    [{"id": x.id, "label": x.label, "status": x.status, "detail": x.detail} for x in s.steps],
            "finished": s.finished,
            "result":   s.result,
            "error":    s.error,
        }
        yield {"data": json.dumps(initial)}

        if s.finished:
            pt.cleanup_session(session_id)
            return

        # Stream updates
        while True:
            try:
                data = await asyncio.wait_for(q.get(), timeout=120.0)
                yield {"data": data}
                parsed = json.loads(data)
                if parsed.get("finished"):
                    pt.cleanup_session(session_id)
                    break
            except asyncio.TimeoutError:
                yield {"data": json.dumps({"heartbeat": True})}

    return EventSourceResponse(events())


# ── CRUD Endpoints ─────────────────────────────────────────────

@app.get("/api/voice/profiles")
async def list_profiles(user_id: str = None):
    return {"profiles": get_all_voice_profiles(user_id)}


@app.get("/api/voice/profiles/{pid}")
async def get_profile_detail(pid: str):
    try:
        profile = get_voice_profile(pid)
    except Exception:
        raise HTTPException(404, "Profile not found")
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


# ── Health Check ───────────────────────────────────────────────

@app.get("/")
async def health():
    import torch
    gpu = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU only"
    return {"status": "VoiceForge v2 running", "device": gpu}

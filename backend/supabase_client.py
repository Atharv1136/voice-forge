# supabase_client.py
# Adapted to match the existing frontend DB schema:
#   voice_profiles: user_id, name, accent_color, quality, sample_duration_seconds, sample_url, original_file_url
#   generations: user_id, profile_id, language, text, label, duration_seconds, audio_url

import os
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()
supabase: Client = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_SERVICE_KEY"))


def _quality_label(duration: float) -> str:
    if duration < 6:    return "poor"
    if duration < 12:   return "acceptable"
    if duration < 20:   return "good"
    return "excellent"


# ── Voice Profiles ──────────────────────────────────────────────

def create_voice_profile(user_id: str, name: str, accent_color: str, sample_url: str,
                         original_file_url: str, duration: float) -> dict:
    return supabase.table("voice_profiles").insert({
        "user_id": user_id,
        "name": name,
        "accent_color": accent_color,
        "quality": _quality_label(duration),
        "sample_duration_seconds": round(duration, 1),
        "sample_url": sample_url,
        "original_file_url": original_file_url,
    }).execute().data[0]


def get_all_voice_profiles(user_id: str = None) -> list:
    q = supabase.table("voice_profiles").select("*").order("created_at", desc=True)
    if user_id:
        q = q.eq("user_id", user_id)
    return q.execute().data


def get_voice_profile(pid: str) -> dict:
    return supabase.table("voice_profiles").select("*").eq("id", pid).single().execute().data


def delete_voice_profile(pid: str):
    supabase.table("voice_profiles").delete().eq("id", pid).execute()


# ── Generations ─────────────────────────────────────────────────

def log_generation(user_id: str, profile_id: str, text: str, language: str,
                   audio_url: str, duration: float, label: str = "") -> dict:
    return supabase.table("generations").insert({
        "user_id": user_id,
        "profile_id": profile_id,
        "text": text,
        "language": language,
        "audio_url": audio_url,
        "duration_seconds": round(duration, 1),
        "label": label or None,
    }).execute().data[0]


def get_history_for_profile(pid: str) -> list:
    return supabase.table("generations").select("*").eq("profile_id", pid).order("created_at", desc=True).execute().data


def delete_generation(gen_id: str):
    supabase.table("generations").delete().eq("id", gen_id).execute()


# ── Storage ─────────────────────────────────────────────────────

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

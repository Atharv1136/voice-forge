# test_upload.py
import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_SERVICE_KEY")

print(f"URL: {url}")
print(f"Key preview: {key[:15]}...{key[-15:] if key else ''}")

supabase = create_client(url, key)

# Create a small dummy file
dummy_path = "dummy.wav"
with open(dummy_path, "wb") as f:
    f.write(b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x22\x56\x00\x00\x44\xac\x00\x00\x02\x00\x10\x00data\x00\x00\x00\x00")

try:
    print("Attempting upload...")
    res = supabase.storage.from_("raw-uploads").upload(
        path="test_session/dummy.wav",
        file=b"test data",
        file_options={"x-upsert": "true", "content-type": "audio/wav"}
    )
    print("Upload success:", res)
except Exception as e:
    print("Upload failed!")
    print(e)
    import traceback
    traceback.print_exc()
finally:
    if os.path.exists(dummy_path):
        os.remove(dummy_path)

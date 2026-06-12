<div align="center">
  <img src="assets/banner.png" alt="Voice Forge Banner" width="100%">
  
  # 🎙️ Voice Forge
  *A high-fidelity AI Voice Cloning Studio*
</div>

---

## 📖 Overview

**Voice Forge** is an advanced, end-to-end voice cloning application that enables users to upload short audio samples and generate highly realistic, expressive speech using the XTTS v2 engine. It is built with a modern, responsive React/Vite frontend and a powerful FastAPI backend designed for GPU-accelerated AI inference.

## ✨ Key Features

- **High-Fidelity Voice Cloning**: Uses state-of-the-art XTTS v2 to clone voices from as little as 10 seconds of reference audio.
- **Multi-Lingual Support**: Generate speech in English, Hindi, and Marathi seamlessly.
- **Smart Audio Processing**: Automatically trims silence, normalizes volume, and extracts the optimal 10-second vocal conditioning segment (at native 24kHz) for peak model performance.
- **Real-Time Progress Streaming**: SSE (Server-Sent Events) backend provides the frontend with step-by-step UI updates during uploads and voice generation.
- **Cloud Storage & Database**: Integrated with Supabase to save voice profiles, store audio samples securely, and maintain a generation history.
- **Sleek UI/UX**: Built with modern web design principles—featuring dynamic animations, a premium dark mode, and responsive layouts.

## 🏗️ Technology Stack

**Frontend (`/sonic-canvas-studio`)**
- React 19, Vite, TypeScript
- TanStack Router & React Query
- Tailwind CSS & Radix UI (Accessible, customizable components)
- Framer Motion (Micro-animations)

**Backend (`/backend`)**
- Python 3.11+, FastAPI
- Coqui-TTS (XTTS v2 Model)
- PyTorch (CUDA Optimized)
- Librosa & Soundfile (Audio Processing)
- Supabase Python Client

---

## 🚀 Getting Started

### Prerequisites
- **Python 3.11+**
- **Node.js 18+**
- An **NVIDIA GPU** (8GB+ VRAM recommended for XTTS inference)
- A **Supabase** project for the database and storage buckets (`clean-samples`, `raw-uploads`, `generated-audio`).

### 1. Backend Setup

Open a terminal and navigate to the backend directory:
```powershell
cd backend
```

Install the required Python dependencies:
```powershell
pip install -r requirements.txt
```
*(Note: Ensure you have `transformers==4.57.6` and the correct PyTorch/Torchvision versions installed matching your CUDA version).*

Start the FastAPI server:
```powershell
python -m uvicorn main:app --reload
```
The backend will run on `http://localhost:8000`.

### 2. Frontend Setup

Open a new terminal and navigate to the frontend directory:
```powershell
cd sonic-canvas-studio
```

Install the Node dependencies:
```powershell
npm install
```

Start the development server:
```powershell
npm run dev
```
The frontend will be accessible at `http://localhost:5173`.

---

## 🛠️ Configuration (.env)

Make sure to create `.env` files in both the `backend/` and `sonic-canvas-studio/` directories containing your Supabase project credentials.

**Example `backend/.env`:**
```env
SUPABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_anon_key
```

**Example `sonic-canvas-studio/.env`:**
```env
VITE_SUPABASE_URL=your_supabase_url
VITE_SUPABASE_ANON_KEY=your_supabase_anon_key
```

---

## 📄 Usage Notes
- When uploading new reference audio, the backend automatically extracts a clean 10-second window. Avoid uploading audio with background music or heavy noise.
- Ensure you have the rights to clone any voices uploaded to the application.

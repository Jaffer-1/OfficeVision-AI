# OfficeVision AI - Sketch-to-Photorealistic Office Renderer

An AI-powered **Image-to-Image Translation** studio for corporate interior designers and workplace planners. **OfficeVision AI** transforms rough 2D office layout sketches and hand-drawn perspective drawings into photorealistic architectural interior renders while strictly preserving original wall, glazing, workstation, and furniture geometry.

![OfficeVision AI Render Studio](docs/examples/ui_render_studio.png)

---

## Key Capabilities

- **Multi-Source Sketch Input:** Start from 4 built-in perspective office presets, upload `PNG` / `JPG` / `WEBP` line drawings, or sketch directly inside the interactive HTML5 Architectural Sketch Pad (Pen, Straight Wall/Line, Desk/Frame Rectangle, Eraser, toggleable grid overlay, and multi-step Undo/Redo).
- **Structure-Preserving Diffusion Pipeline:** Combines **Realistic Vision V5.1** (`SG161222/Realistic_Vision_V5.1_noVAE`) conditioned on **ControlNet Canny** (`lllyasviel/control_v11p_sd15_canny`) using custom single-ridge stroke extraction and **LCM-LoRA** acceleration (5–6 fast inference steps), plus optional **Gemini Flash Vision** spatial object captioning.
- **Fault-Tolerant Engine Router:** Supports Local ControlNet Diffusion, Google Gemini Image (`gemini-2.5-flash-image`), OpenAI Image (`gpt-image-1`), Replicate ControlNet, Hugging Face Inference, and Offline Structural Preview. In `Auto` mode, quota (`429`), outage (`503`), or DNS/offline errors automatically fall back to cached local ControlNet diffusion.
- **Interactive Inspection & Quantitative Scoring:** Side-by-side **Split Comparison Slider**, **Photoreal** view, **Pin Review** coordinate annotations, one-click PNG export, and automated **Edge Alignment (%)** / **Structural Fidelity (%)** scoring.
- **Corporate Stakeholder Approval Board:** SQLite-persisted gallery filterable by `All Concepts`, `In Review`, `Approved`, and `Changes Requested`. Posting a spatial pin flags revisions; approving a concept signs off and clears resolved revision pins.

---

## Input & Output Examples

All renders below were generated locally using the **ControlNet Canny + Realistic Vision V5.1 + LCM-LoRA** pipeline directly from sketch inputs:

### 1. Open-Plan Tech Studio *(Biophilic Living Studio — Warm Architectural Evening)*
> **Edge Alignment:** `94.8%` · **Structural Fidelity:** `85.9%` · **Status:** Approved

| Input Architectural Sketch | Photorealistic Output Render |
| :---: | :---: |
| ![Biophilic Input Sketch](docs/examples/biophilic_input_sketch.png) | ![Biophilic Output Render](docs/examples/biophilic_output_render.png) |

### 2. Executive Corner Suite *(Modern Oak & Glass — Golden Hour Sunlight)*
> **Edge Alignment:** `94.8%` · **Structural Fidelity:** `83.6%`

| Input Architectural Sketch | Photorealistic Output Render |
| :---: | :---: |
| ![Executive Input Sketch](docs/examples/executive_input_sketch.png) | ![Executive Output Render](docs/examples/executive_output_render.png) |

### 3. Custom Hand-Drawn Canvas Sketch *(Industrial Tech Loft — Golden Hour Sunlight)*
> **Edge Alignment:** `97.0%` · **Structural Fidelity:** `83.4%` · **Source:** Live HTML5 Sketch Pad

| Hand-Drawn Sketch Pad Input | Photorealistic Output Render |
| :---: | :---: |
| ![Canvas Input Sketch](docs/examples/canvas_input_sketch.png) | ![Canvas Output Render](docs/examples/canvas_output_render.png) |

---

## Workspace Previews

| Interactive HTML5 Sketch Pad | Corporate Stakeholder Approval Board |
| :---: | :---: |
| ![Interactive Sketch Pad](docs/examples/ui_sketch_pad.png) | ![Approval Board](docs/examples/ui_approval_board.png) |

---

## System Architecture

![OfficeVision AI Architecture](docs/examples/architecture_diagram.png)

### Technology Stack
| Layer | Technologies |
| :--- | :--- |
| **Frontend (`frontend/`)** | React 19, TypeScript, Vite, Tailwind CSS v4, Framer Motion, Lucide Icons, Glass UI CSS |
| **Backend (`backend/`)** | Python 3.12+, FastAPI, Uvicorn, Pydantic v2, Pillow, NumPy |
| **Generative AI & ML** | PyTorch, Hugging Face Diffusers, PEFT (`LCM-LoRA`), ControlNet Canny, Google GenAI SDK (`Gemini Flash Vision`), Optional PyTorch Pix2Pix (`UNetGenerator` + `PatchGANDiscriminator`) |
| **Persistence** | SQLite (`renders` and `comments` tables with `ON DELETE CASCADE`) + local PNG file storage |

---

## Project Structure

```text
├── backend/
│   ├── app/
│   │   ├── engines/
│   │   │   ├── base.py               # Architectural styles, lighting, materials & prompt builder
│   │   │   ├── controlnet_engine.py  # Single-ridge edge extraction + ControlNet LCM pipeline
│   │   │   ├── gemini_engine.py      # Optional Google Gemini image translation engine
│   │   │   ├── openai_engine.py      # Optional OpenAI gpt-image-1 engine
│   │   │   ├── replicate_engine.py   # Optional Replicate ControlNet engine
│   │   │   ├── huggingface_engine.py # Optional Hugging Face Inference engine
│   │   │   ├── local_pix2pix.py      # Offline UNet Pix2Pix / structural shading engine
│   │   │   └── router.py             # Fault-tolerant multi-engine router with auto fallback
│   │   ├── config.py                 # Environment & runtime settings management
│   │   ├── main.py                   # FastAPI REST endpoints & image payload encoding
│   │   ├── metrics.py                # Sobel edge recall, structural correlation & contrast metrics
│   │   ├── samples.py                # 4 built-in perspective office layout generators
│   │   ├── schemas.py                # Pydantic request/response models
│   │   └── storage.py                # SQLite persistence for renders and spatial pin comments
│   ├── ml/                           # Optional PyTorch Pix2Pix UNet + PatchGAN training pipeline
│   ├── tests/test_api.py             # End-to-end API, router & PyTorch tensor shape tests
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── components/               # Header, SketchInputPanel, InteractiveCanvas, ControlDock,
│       │                             # ThemedSelect, ComparisonViewport, ApprovalBoard, EngineSettingsModal
│       ├── services/api.ts           # Typed REST client
│       ├── types/index.ts            # Shared TypeScript interfaces
│       ├── App.tsx                   # Studio state & Framer Motion shell
│       └── index.css                 # Frosted Glass UI & studio drafting grid styles
├── docs/examples/                    # Showcase input sketches, renders & UI screenshots
├── colab_t4_backend.ipynb            # Free Google Colab NVIDIA T4 GPU backend launcher
├── .env.example                      # Template environment variables (never commit .env)
└── start.ps1                         # One-command Windows PowerShell launcher
```

---

## Quick Start (Local)

### Prerequisites
- **Python 3.12+** and **Node.js 20+**

### Option A: One-Command Launcher (Windows)
```powershell
.\start.ps1
```

### Option B: Manual Startup

1. **Configure Optional Environment Variables:**
   Copy `.env.example` to `.env` if you want to enable optional cloud API keys (no paid key is required for local ControlNet rendering):
   ```powershell
   Copy-Item .env.example .env
   ```

2. **Start the Backend (FastAPI on port `8000`):**
   ```powershell
   cd backend
   pip install -r requirements.txt
   python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```

3. **Start the Frontend (React + Vite on port `5173`):**
   ```powershell
   cd frontend
   npm install
   npm run dev -- --port 5173
   ```

Open **http://localhost:5173/** in your browser (interactive API documentation is available at **http://127.0.0.1:8000/docs**).

---

## Optional: Fast GPU Rendering on Google Colab (T4 GPU)

Running 512px ControlNet diffusion locally on CPU takes roughly 2–4 minutes per render. For **~4–6 second renders** using a free **NVIDIA T4 GPU**, upload [`colab_t4_backend.ipynb`](colab_t4_backend.ipynb) to Google Colab (`Runtime -> Change runtime type -> T4 GPU`), run its cells, and set the printed Ngrok URL as the `/api` proxy target inside [`frontend/vite.config.ts`](frontend/vite.config.ts).

---

## Testing & Verification

Run the automated backend API, fallback routing, and PyTorch model test suite:
```powershell
python -m pytest backend/tests/test_api.py -v
```

Verify the TypeScript + Vite production frontend bundle:
```powershell
cd frontend
npm run build
```

"""FastAPI entry point for OfficeVision AI: Sketch-to-Photoreal Office Renderer."""

from __future__ import annotations

import time
from base64 import b64decode, b64encode
from io import BytesIO
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from PIL import Image

from .config import RENDERS_DIR, settings
from .engines.base import LIGHTING, STYLES, build_architectural_prompt, get_presets_catalog
from .engines.router import engine_router
from .metrics import compute_render_metrics
from .samples import get_sample_presets
from .schemas import (
    CreateCommentRequest,
    EngineSettingsUpdate,
    EngineStatusResponse,
    PinComment,
    PresetsCatalog,
    RenderRecord,
    RenderRequest,
    SamplePreset,
    UpdateStatusRequest,
)
from .storage import storage

app = FastAPI(
    title="OfficeVision AI API",
    description="Sketch-to-Photorealistic Office Interior Renderer & Stakeholder Approval Studio",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _decode_base64_image(data_url: str) -> Image.Image:
    payload = data_url.strip()
    if "," in payload and payload.startswith("data:"):
        _, payload = payload.split(",", 1)
    try:
        raw = b64decode(payload)
        img = Image.open(BytesIO(raw)).convert("RGB")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid sketch image payload: {exc}") from exc

    max_dim = 1280
    if max(img.size) > max_dim:
        img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
    return img


def _encode_data_url(img: Image.Image) -> str:
    buf = BytesIO()
    img.convert("RGB").save(buf, format="PNG")
    return "data:image/png;base64," + b64encode(buf.getvalue()).decode("ascii")


@app.get("/api/health")
async def health() -> dict[str, object]:
    return {"status": "ok", "service": "officevision-ai", "engine": engine_router.status().model_dump()}


@app.get("/api/presets", response_model=PresetsCatalog)
async def list_presets() -> PresetsCatalog:
    return get_presets_catalog()


@app.get("/api/samples", response_model=list[SamplePreset])
async def list_samples() -> list[SamplePreset]:
    return get_sample_presets()


@app.get("/api/engine", response_model=EngineStatusResponse)
async def get_engine_status() -> EngineStatusResponse:
    return engine_router.status()


@app.post("/api/engine", response_model=EngineStatusResponse)
async def update_engine_settings(payload: EngineSettingsUpdate) -> EngineStatusResponse:
    if payload.default_engine is not None:
        settings.default_engine = payload.default_engine
    if payload.gemini_api_key is not None:
        settings.gemini_api_key = payload.gemini_api_key.strip()
    if payload.gemini_image_model is not None and payload.gemini_image_model.strip():
        settings.gemini_image_model = payload.gemini_image_model.strip()
    if payload.openai_api_key is not None:
        settings.openai_api_key = payload.openai_api_key.strip()
    if payload.openai_image_model is not None and payload.openai_image_model.strip():
        settings.openai_image_model = payload.openai_image_model.strip()
    if payload.replicate_api_token is not None:
        settings.replicate_api_token = payload.replicate_api_token.strip()
    if payload.replicate_model is not None and payload.replicate_model.strip():
        settings.replicate_model = payload.replicate_model.strip()
    if payload.hf_token is not None:
        settings.hf_token = payload.hf_token.strip()
    if payload.hf_image_model is not None and payload.hf_image_model.strip():
        settings.hf_image_model = payload.hf_image_model.strip()
    if payload.pix2pix_checkpoint_path is not None:
        settings.pix2pix_checkpoint_path = payload.pix2pix_checkpoint_path.strip()
    settings.save_runtime_settings()
    return engine_router.status()


@app.post("/api/engine/test")
async def test_engine_connection() -> dict[str, object]:
    if settings.gemini_api_key:
        return engine_router.gemini.test_connection()
    if settings.openai_api_key:
        return {"ok": True, "provider": "openai", "message": "OPENAI_API_KEY is configured.", "available_models": [settings.openai_image_model]}
    if settings.replicate_api_token:
        return {"ok": True, "provider": "replicate", "message": "REPLICATE_API_TOKEN is configured.", "available_models": [settings.replicate_model]}
    if settings.hf_token:
        return {"ok": True, "provider": "huggingface", "message": "HF_TOKEN is configured.", "available_models": [settings.hf_image_model]}
    return {
        "ok": False,
        "provider": "local",
        "message": "No cloud photoreal AI API key configured yet.",
        "available_models": [],
    }


@app.post("/api/render", response_model=RenderRecord)
async def render_sketch(req: RenderRequest) -> RenderRecord:
    sketch_img = _decode_base64_image(req.sketch_base64)
    prompt = build_architectural_prompt(req)

    t0 = time.perf_counter()
    try:
        rendered_img, engine_used, mode_label, is_photoreal_ai = engine_router.render(
            sketch_img, req, prompt
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Rendering engine error: {exc}") from exc

    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    metrics = compute_render_metrics(sketch_img, rendered_img, elapsed_ms)

    style_label = STYLES.get(req.style_id, STYLES["modern-oak-glass"]).label
    lighting_label = LIGHTING.get(req.lighting_id, LIGHTING["golden-hour"]).label

    record = storage.save_render(
        sketch_img=sketch_img,
        render_img=rendered_img,
        project_name=req.project_name.strip() or "HQ Workplace Concept",
        style_id=req.style_id,
        style_label=style_label,
        lighting_id=req.lighting_id,
        lighting_label=lighting_label,
        flooring=req.flooring,
        partition_type=req.partition_type,
        greenery_level=req.greenery_level,
        structure_fidelity=req.structure_fidelity,
        photorealism=req.photorealism,
        seed=req.seed,
        custom_notes=req.custom_notes,
        prompt_used=prompt,
        engine_used=engine_used,
        engine_mode_label=mode_label,
        is_photoreal_ai=is_photoreal_ai,
        metrics=metrics,
    )
    record.sketch_data_url = _encode_data_url(sketch_img)
    record.render_data_url = _encode_data_url(rendered_img)
    return record


@app.get("/api/renders", response_model=list[RenderRecord])
async def list_renders() -> list[RenderRecord]:
    return storage.list_renders(limit=30)


@app.get("/api/renders/{render_id}", response_model=RenderRecord)
async def get_render(render_id: str) -> RenderRecord:
    record = storage.get_render(render_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Render not found.")
    return record


@app.patch("/api/renders/{render_id}/status", response_model=RenderRecord)
async def update_render_status(render_id: str, payload: UpdateStatusRequest) -> RenderRecord:
    updated = storage.update_status(render_id, payload.status, payload.reviewer.strip() or "Design Lead")
    if updated is None:
        raise HTTPException(status_code=404, detail="Render not found.")
    return updated


@app.post("/api/renders/{render_id}/comments", response_model=PinComment)
async def add_render_comment(render_id: str, payload: CreateCommentRequest) -> PinComment:
    created = storage.add_comment(
        render_id,
        x_pct=payload.x_pct,
        y_pct=payload.y_pct,
        author=payload.author.strip(),
        role=payload.role.strip() or "Corporate Stakeholder",
        comment=payload.comment.strip(),
    )
    if created is None:
        raise HTTPException(status_code=404, detail="Render not found.")
    return created


@app.delete("/api/renders/{render_id}")
async def delete_render(render_id: str) -> dict[str, bool]:
    deleted = storage.delete_render(render_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Render not found.")
    return {"deleted": True}


@app.get("/api/files/{filename}")
async def get_render_file(filename: str) -> FileResponse:
    safe_name = Path(filename).name
    target = RENDERS_DIR / safe_name
    if not target.is_file():
        raise HTTPException(status_code=404, detail="File not found.")
    return FileResponse(target, media_type="image/png")

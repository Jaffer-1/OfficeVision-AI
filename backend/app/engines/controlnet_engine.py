"""Local Diffusion ControlNet + LCM-LoRA + Gemini Flash Vision Photorealistic Engine."""

from __future__ import annotations

import importlib.util
import os
import threading
from typing import Any

os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

import numpy as np
from PIL import Image, ImageFilter

from ..config import settings
from ..schemas import RenderConfigPayload
from .base import FLOORING_OPTIONS


def _box_blur_np(arr: np.ndarray, radius: int) -> np.ndarray:
    k = radius * 2 + 1
    pad_y = np.pad(arr, ((radius, radius), (0, 0)), mode="reflect")
    csum_y = np.cumsum(np.pad(pad_y, ((1, 0), (0, 0)), mode="constant"), axis=0)
    blur_y = (csum_y[k:] - csum_y[:-k]) / k

    pad_x = np.pad(blur_y, ((0, 0), (radius, radius)), mode="reflect")
    csum_x = np.cumsum(np.pad(pad_x, ((0, 0), (1, 0)), mode="constant"), axis=1)
    return (csum_x[:, k:] - csum_x[:, :-k]) / k


def _sketch_to_canny_image(sketch: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """
    Extracts crisp single-pixel centerlines directly from pencil/ink strokes using local
    high-pass contrast + non-maximum suppression (avoiding Sobel hollow double-edges).
    """
    resized = (
        sketch.convert("L")
        .resize((target_w, target_h), Image.Resampling.LANCZOS)
        .filter(ImageFilter.GaussianBlur(radius=0.5))
    )
    gray = np.asarray(resized, dtype=np.float32) / 255.0

    # Local high-pass stroke detector -> single ridge per drawn line (no hollow double rails)
    local_bg = _box_blur_np(gray, radius=4)
    ink_hp = np.clip(local_bg - gray, 0.0, 1.0)

    # 4-direction non-maximum suppression keeping thin continuous outlines (no 1px gaps)
    sp = np.pad(ink_hp, ((1, 1), (1, 1)), mode="constant")
    is_peak_x = (ink_hp >= sp[1:-1, :-2]) & (ink_hp >= sp[1:-1, 2:])
    is_peak_y = (ink_hp >= sp[:-2, 1:-1]) & (ink_hp >= sp[2:, 1:-1])
    thinned = np.where(is_peak_x | is_peak_y, ink_hp, ink_hp * 0.35)

    edges = np.where(thinned > 0.09, np.clip(thinned * 2.8, 0.0, 1.0), 0.0)
    edge_u8 = (edges * 255.0).astype(np.uint8)
    return Image.fromarray(edge_u8, mode="L").convert("RGB")


def _describe_sketch_with_gemini_flash(sketch: Image.Image) -> str:
    """
    Uses free-tier Gemini Flash Lite vision-to-text (if GEMINI_API_KEY is set) to identify
    exact furniture items and their left/center/right spatial placement in the sketch.
    """
    if not settings.gemini_api_key:
        return ""
    try:
        from google import genai

        client = genai.Client(api_key=settings.gemini_api_key)
        thumb = sketch.convert("RGB").copy()
        thumb.thumbnail((640, 640), Image.Resampling.LANCZOS)
        prompt = (
            "In under 20 words, name the main furniture items and left/center/right positions in this office sketch "
            "(e.g., glass room left, 3 black computer monitors and swivel chairs on center desk, 2 armchairs back right). "
            "Focus on screens, desks, chairs, and windows; phrase only."
        )
        for model_name in ("gemini-3.5-flash-lite", "gemini-flash-latest", "gemini-3.8-flash"):
            try:
                resp = client.models.generate_content(
                    model=model_name,
                    contents=[prompt, thumb],
                )
                text = (getattr(resp, "text", "") or "").strip()
                if text:
                    return text[:150]
            except Exception:
                continue
        return ""
    except Exception:
        return ""


def _build_clip_prompt(config: RenderConfigPayload, vision_caption: str) -> tuple[str, str]:
    """Builds a compact (<74 token) object-faithful architectural photography prompt."""
    style_tags = {
        "modern-oak-glass": "warm oak walnut wood, leather seating, black-framed glass wall",
        "nordic-minimalist": "pale birch desks, crisp white walls, grey mesh chairs, glass wall",
        "biophilic-studio": "warm cedar wood, indoor planters, bright modern studio",
        "industrial-loft": "smooth concrete, walnut tables, black steel glass frames",
        "executive-marble": "walnut cabinetry, cream marble floor, leather chairs, glass wall",
    }.get(config.style_id, "warm oak wood, modern office furniture, glass partitions")

    light_tags = {
        "golden-hour": "bright sunlit interior, linear ceiling LEDs, blue sky window",
        "natural-daylight": "bright natural daylight, white ceiling, skyline window",
        "warm-evening": "well-lit interior, ceiling cove LEDs, dusk skyline window",
        "soft-studio": "bright evenly lit interior, white ceiling, clean lighting",
    }.get(config.lighting_id, "bright sunlit interior, white ceiling")

    floor_label = FLOORING_OPTIONS.get(config.flooring, FLOORING_OPTIONS["warm-oak"]).label
    scene = f"{vision_caption}, " if vision_caption else ""
    extra = f"{config.custom_notes.strip()[:80]}, " if config.custom_notes.strip() else ""

    positive = (
        f"bright architectural photo of a modern office, {scene}"
        f"{style_tags}, {floor_label}, {light_tags}, {extra}"
        "photorealistic, sharp focus"
    )
    negative = (
        "plants on desk, foliage on monitors, dark room, dim, black ceiling, grid lines, "
        "pencil sketch, drawing, line art, monochrome, sepia, cartoon, blurry, distorted"
    )
    return positive, negative


class LocalControlNetEngine:
    """
    Free, offline photorealistic sketch-to-image translation using:
      - Base: SG161222/Realistic_Vision_V5.1_noVAE
      - Conditioning: lllyasviel/control_v11p_sd15_canny (thin 1px architectural lines)
      - Vision Prompting: gemini-3.5-flash-lite (spatial object inventory when key is set)
      - Acceleration: latent-consistency/lcm-lora-sdv1-5
    """

    name = "local-controlnet-lcm"
    is_photoreal_ai = True

    BASE_MODEL = "SG161222/Realistic_Vision_V5.1_noVAE"
    CONTROLNET_MODEL = "lllyasviel/control_v11p_sd15_canny"
    LCM_LORA = "latent-consistency/lcm-lora-sdv1-5"

    def __init__(self) -> None:
        self._pipe: Any = None
        self._lock = threading.Lock()
        self._device_str = "CPU"

    def is_available(self) -> bool:
        return (
            importlib.util.find_spec("diffusers") is not None
            and importlib.util.find_spec("peft") is not None
        )

    @property
    def mode_label(self) -> str:
        return f"Local ControlNet Diffusion ({self._device_str})"

    def _get_pipeline(self) -> Any:
        if self._pipe is not None:
            return self._pipe

        with self._lock:
            if self._pipe is not None:
                return self._pipe

            import torch
            from diffusers import ControlNetModel, LCMScheduler, StableDiffusionControlNetPipeline

            has_cuda = torch.cuda.is_available()
            device = "cuda" if has_cuda else "cpu"
            dtype = torch.float16 if has_cuda else torch.float32
            self._device_str = "CUDA" if has_cuda else "CPU"

            if not has_cuda:
                cpu_threads = max(4, min(10, os.cpu_count() or 6))
                torch.set_num_threads(cpu_threads)

            try:
                controlnet = ControlNetModel.from_pretrained(
                    self.CONTROLNET_MODEL,
                    torch_dtype=dtype,
                    local_files_only=True,
                )
                pipe = StableDiffusionControlNetPipeline.from_pretrained(
                    self.BASE_MODEL,
                    controlnet=controlnet,
                    torch_dtype=dtype,
                    safety_checker=None,
                    requires_safety_checker=False,
                    local_files_only=True,
                )
                pipe.load_lora_weights(self.LCM_LORA, local_files_only=True)
            except Exception:
                controlnet = ControlNetModel.from_pretrained(
                    self.CONTROLNET_MODEL,
                    torch_dtype=dtype,
                )
                pipe = StableDiffusionControlNetPipeline.from_pretrained(
                    self.BASE_MODEL,
                    controlnet=controlnet,
                    torch_dtype=dtype,
                    safety_checker=None,
                    requires_safety_checker=False,
                )
                pipe.load_lora_weights(self.LCM_LORA)
            pipe.fuse_lora()
            pipe.scheduler = LCMScheduler.from_config(pipe.scheduler.config)
            pipe.to(device)

            self._pipe = pipe
            return self._pipe

    def render(self, sketch: Image.Image, config: RenderConfigPayload, prompt: str) -> Image.Image:
        import torch

        pipe = self._get_pipeline()
        orig_w, orig_h = sketch.size

        max_side = 640 if self._device_str == "CUDA" else 576
        scale = max_side / max(orig_w, orig_h)
        target_w = max(256, int(round((orig_w * scale) / 8) * 8))
        target_h = max(256, int(round((orig_h * scale) / 8) * 8))

        canny_img = _sketch_to_canny_image(sketch, target_w, target_h)
        vision_caption = _describe_sketch_with_gemini_flash(sketch)
        positive_prompt, negative_prompt = _build_clip_prompt(config, vision_caption)

        steps = 6
        cn_scale = float(np.clip(0.64 + 0.26 * config.structure_fidelity, 0.64, 0.90))
        generator = torch.Generator(device="cpu").manual_seed(int(config.seed))

        with torch.inference_mode():
            result = pipe(
                prompt=positive_prompt,
                negative_prompt=negative_prompt,
                image=canny_img,
                width=target_w,
                height=target_h,
                num_inference_steps=steps,
                guidance_scale=1.7,
                controlnet_conditioning_scale=cn_scale,
                control_guidance_end=0.84,
                generator=generator,
            ).images[0]

        if result.size != (orig_w, orig_h):
            result = result.resize((orig_w, orig_h), Image.Resampling.LANCZOS)
        return result.convert("RGB")

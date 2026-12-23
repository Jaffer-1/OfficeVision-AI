"""Hugging Face Inference API adapter for ControlNet / Image-to-Image rendering."""

from __future__ import annotations

from io import BytesIO
from PIL import Image

from ..config import settings
from ..schemas import RenderConfigPayload


class HuggingFaceRenderEngine:
    """Translates an office sketch using Hugging Face InferenceClient."""

    name = "huggingface-controlnet"
    mode_label = "Cloud Photoreal AI (Hugging Face)"
    is_photoreal_ai = True

    def is_available(self) -> bool:
        return bool(settings.hf_token)

    def render(self, sketch: Image.Image, config: RenderConfigPayload, prompt: str) -> Image.Image:
        if not settings.hf_token:
            raise RuntimeError("HF_TOKEN is not configured.")

        from huggingface_hub import InferenceClient

        sketch_rgb = sketch.convert("RGB")
        buf = BytesIO()
        sketch_rgb.save(buf, format="PNG")

        client = InferenceClient(token=settings.hf_token)
        result_img = client.image_to_image(
            image=buf.getvalue(),
            prompt=prompt,
            negative_prompt="pencil sketch, wireframe, line art, low quality, blurry",
            model=settings.hf_image_model,
            strength=float(max(0.45, min(0.85, 1.15 - config.structure_fidelity * 0.5))),
            guidance_scale=7.5,
        )
        out = result_img.convert("RGB")
        if out.size != sketch_rgb.size:
            out = out.resize(sketch_rgb.size, Image.Resampling.LANCZOS)
        return out

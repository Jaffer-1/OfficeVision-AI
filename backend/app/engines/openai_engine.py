"""OpenAI Image Edit adapter for Sketch-to-Photoreal office rendering."""

from __future__ import annotations

from base64 import b64decode
from io import BytesIO
from PIL import Image

from ..config import settings
from ..schemas import RenderConfigPayload


class OpenAIRenderEngine:
    """Translates an architectural sketch into a photoreal render via OpenAI Image Edit API."""

    name = "openai-gpt-image"
    mode_label = "Cloud Photoreal AI (OpenAI Image)"
    is_photoreal_ai = True

    def is_available(self) -> bool:
        return bool(settings.openai_api_key)

    def render(self, sketch: Image.Image, config: RenderConfigPayload, prompt: str) -> Image.Image:
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is not configured.")

        from openai import OpenAI

        client = OpenAI(api_key=settings.openai_api_key)
        sketch_rgb = sketch.convert("RGB")

        buf = BytesIO()
        sketch_rgb.save(buf, format="PNG")
        buf.seek(0)
        buf.name = "sketch.png"

        result = client.images.edit(
            model=settings.openai_image_model,
            image=buf,
            prompt=prompt,
        )

        b64 = result.data[0].b64_json
        if not b64:
            raise RuntimeError("OpenAI image edit returned empty image data.")

        img = Image.open(BytesIO(b64decode(b64))).convert("RGB")
        if img.size != sketch_rgb.size:
            img = img.resize(sketch_rgb.size, Image.Resampling.LANCZOS)
        return img

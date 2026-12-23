"""Replicate ControlNet Scribble / Image-to-Image adapter."""

from __future__ import annotations

from base64 import b64encode
from io import BytesIO
from urllib.request import urlopen
from PIL import Image

from ..config import settings
from ..schemas import RenderConfigPayload


class ReplicateRenderEngine:
    """Translates an office sketch into a photorealistic render using Replicate ControlNet."""

    name = "replicate-controlnet"
    mode_label = "Cloud Photoreal AI (Replicate ControlNet)"
    is_photoreal_ai = True

    def is_available(self) -> bool:
        return bool(settings.replicate_api_token)

    def render(self, sketch: Image.Image, config: RenderConfigPayload, prompt: str) -> Image.Image:
        if not settings.replicate_api_token:
            raise RuntimeError("REPLICATE_API_TOKEN is not configured.")

        import replicate

        sketch_rgb = sketch.convert("RGB")
        buf = BytesIO()
        sketch_rgb.save(buf, format="PNG")
        data_uri = "data:image/png;base64," + b64encode(buf.getvalue()).decode("ascii")

        client = replicate.Client(api_token=settings.replicate_api_token)
        output = client.run(
            settings.replicate_model,
            input={
                "image": data_uri,
                "prompt": prompt,
                "a_prompt": "photorealistic architectural photography, 8k, natural global illumination, PBR materials",
                "n_prompt": "pencil sketch, line drawing, cartoon, blurry, distorted geometry, low quality",
                "num_samples": "1",
                "ddim_steps": 25,
                "scale": 8.5,
                "seed": config.seed,
            },
        )

        # Replicate outputs a list of URLs or FileOutput objects
        items = list(output) if not isinstance(output, (str, bytes)) else [output]
        target = items[-1]
        url = getattr(target, "url", None) or str(target)
        with urlopen(url, timeout=60) as resp:
            raw = resp.read()
        img = Image.open(BytesIO(raw)).convert("RGB")
        if img.size != sketch_rgb.size:
            img = img.resize(sketch_rgb.size, Image.Resampling.LANCZOS)
        return img

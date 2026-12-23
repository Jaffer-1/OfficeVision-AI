"""Google Gemini Image-to-Image translation adapter."""

from __future__ import annotations

from io import BytesIO
from PIL import Image

from ..config import settings
from ..schemas import RenderConfigPayload

SUPPORTED_ASPECTS: list[tuple[str, float]] = [
    ("1:1", 1.0),
    ("4:3", 4 / 3),
    ("3:4", 3 / 4),
    ("16:9", 16 / 9),
    ("9:16", 9 / 16),
    ("3:2", 3 / 2),
    ("2:3", 2 / 3),
]

FALLBACK_IMAGE_MODELS = [
    "gemini-2.5-flash-image",
    "gemini-2.5-flash-image-preview",
    "gemini-2.0-flash-exp-image-generation",
    "gemini-2.0-flash-preview-image-generation",
    "gemini-3.1-flash-image-preview",
]


def _nearest_aspect_ratio(width: int, height: int) -> str:
    ratio = width / max(height, 1)
    best_label, _ = min(SUPPORTED_ASPECTS, key=lambda item: abs(item[1] - ratio))
    return best_label


def _extract_image_from_response(response: object) -> Image.Image | None:
    candidates = getattr(response, "candidates", None) or []
    for candidate in candidates:
        content = getattr(candidate, "content", None)
        parts = getattr(content, "parts", None) or []
        for part in parts:
            inline = getattr(part, "inline_data", None)
            if inline and getattr(inline, "data", None):
                return Image.open(BytesIO(inline.data)).convert("RGB")
    return None


class GeminiRenderEngine:
    """Translates an architectural sketch into a photoreal render via Google Gemini Image API."""

    name = "gemini-image"
    mode_label = "Cloud Photoreal AI (Google Gemini)"
    is_photoreal_ai = True

    def is_available(self) -> bool:
        return bool(settings.gemini_api_key)

    def test_connection(self) -> dict[str, object]:
        if not settings.gemini_api_key:
            return {
                "ok": False,
                "provider": "gemini",
                "message": "GEMINI_API_KEY is not configured.",
                "available_models": [],
            }
        from google import genai

        client = genai.Client(api_key=settings.gemini_api_key)
        try:
            models = list(client.models.list())
            names = [getattr(m, "name", "").replace("models/", "") for m in models]
            image_models = [n for n in names if "image" in n or "imagen" in n]
            configured_ok = settings.gemini_image_model in names
            return {
                "ok": True,
                "provider": "gemini",
                "message": (
                    f"API key valid. Selected model '{settings.gemini_image_model}' "
                    + ("found." if configured_ok else "not in model list—pick one of the image models below.")
                ),
                "available_models": image_models[:12],
            }
        except Exception as exc:
            return {
                "ok": False,
                "provider": "gemini",
                "message": f"Gemini key test failed: {exc}",
                "available_models": [],
            }

    def render(self, sketch: Image.Image, config: RenderConfigPayload, prompt: str) -> Image.Image:
        if not settings.gemini_api_key:
            raise RuntimeError("GEMINI_API_KEY is not configured.")

        from google import genai
        from google.genai import types

        client = genai.Client(api_key=settings.gemini_api_key)
        sketch_rgb = sketch.convert("RGB")
        aspect = _nearest_aspect_ratio(*sketch_rgb.size)

        candidate_models = [settings.gemini_image_model] + [
            m for m in FALLBACK_IMAGE_MODELS if m != settings.gemini_image_model
        ]

        last_err: Exception | None = None
        for model_name in candidate_models:
            configs_to_try = [
                types.GenerateContentConfig(
                    response_modalities=["TEXT", "IMAGE"],
                    image_config=types.ImageConfig(aspect_ratio=aspect),
                ),
                types.GenerateContentConfig(
                    response_modalities=["TEXT", "IMAGE"],
                ),
            ]
            for cfg in configs_to_try:
                try:
                    response = client.models.generate_content(
                        model=model_name,
                        contents=[prompt, sketch_rgb],
                        config=cfg,
                    )
                    img = _extract_image_from_response(response)
                    if img is not None:
                        if img.size != sketch_rgb.size:
                            img = img.resize(sketch_rgb.size, Image.Resampling.LANCZOS)
                        return img
                    text_note = getattr(response, "text", "") or "No image returned."
                    last_err = RuntimeError(f"{model_name} returned text instead of image: {text_note[:180]}")
                    break
                except Exception as exc:
                    last_err = exc
                    msg = str(exc).lower()
                    # If image_config is unsupported on this model, try next config without image_config
                    if "image_config" in msg or "aspect" in msg or "invalid_argument" in msg:
                        continue
                    # If model doesn't exist / isn't found, move to next candidate model
                    if "not_found" in msg or "404" in msg or "not supported" in msg:
                        break
                    # Quota / auth errors apply across models -> surface immediately
                    if "429" in msg or "resource_exhausted" in msg or "quota" in msg:
                        raise RuntimeError(
                            f"Gemini API quota/billing error on '{model_name}': {exc}. "
                            "Note: Google AI Studio free tier often grants 0 image-generation quota; "
                            "enable Pay-as-you-go billing on your Gemini project or connect Replicate/OpenAI/Hugging Face."
                        ) from exc
                    if "401" in msg or "403" in msg or "api_key" in msg or "permission" in msg:
                        raise RuntimeError(f"Gemini API authentication error: {exc}") from exc
                    break

        raise RuntimeError(f"Gemini image generation failed: {last_err}")

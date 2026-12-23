"""Engine routing and status reporting for OfficeVision AI."""

from __future__ import annotations

from PIL import Image

from ..config import settings
from ..schemas import EngineChoice, EngineStatusResponse, RenderConfigPayload
from .controlnet_engine import LocalControlNetEngine
from .gemini_engine import GeminiRenderEngine
from .huggingface_engine import HuggingFaceRenderEngine
from .local_pix2pix import LocalPix2PixEngine
from .openai_engine import OpenAIRenderEngine
from .replicate_engine import ReplicateRenderEngine


class EngineRouter:
    """Selects and invokes the requested or best-available sketch-to-render engine."""

    def __init__(self) -> None:
        self.controlnet = LocalControlNetEngine()
        self.gemini = GeminiRenderEngine()
        self.openai = OpenAIRenderEngine()
        self.replicate = ReplicateRenderEngine()
        self.huggingface = HuggingFaceRenderEngine()
        self.local = LocalPix2PixEngine()

    def status(self) -> EngineStatusResponse:
        cn_ok = self.controlnet.is_available()
        gem_ok = self.gemini.is_available()
        oai_ok = self.openai.is_available()
        rep_ok = self.replicate.is_available()
        hf_ok = self.huggingface.is_available()
        ckpt_ok = self.local.has_checkpoint()
        photoreal_ready = cn_ok or gem_ok or oai_ok or rep_ok or hf_ok or ckpt_ok

        choice = settings.default_engine
        if choice == "controlnet":
            desc = self.controlnet.mode_label
        elif choice == "gemini" and gem_ok:
            desc = f"Google Gemini ({settings.gemini_image_model})"
        elif choice == "openai" and oai_ok:
            desc = f"OpenAI Image ({settings.openai_image_model})"
        elif choice == "replicate" and rep_ok:
            desc = "Replicate ControlNet"
        elif choice == "huggingface" and hf_ok:
            desc = f"Hugging Face ({settings.hf_image_model})"
        elif choice == "auto":
            if oai_ok:
                desc = f"Auto -> OpenAI Image ({settings.openai_image_model})"
            elif rep_ok:
                desc = "Auto -> Replicate ControlNet"
            elif hf_ok:
                desc = f"Auto -> Hugging Face ({settings.hf_image_model})"
            elif cn_ok:
                desc = (
                    f"Auto -> {self.controlnet.mode_label} + Gemini Flash Vision"
                    if gem_ok
                    else f"Auto -> {self.controlnet.mode_label}"
                )
            elif gem_ok:
                desc = f"Auto -> Google Gemini ({settings.gemini_image_model})"
            else:
                desc = self.local.mode_label
        else:
            desc = self.local.mode_label

        return EngineStatusResponse(
            default_engine=settings.default_engine,
            gemini_configured=gem_ok,
            gemini_image_model=settings.gemini_image_model,
            openai_configured=oai_ok,
            openai_image_model=settings.openai_image_model,
            replicate_configured=rep_ok,
            replicate_model=settings.replicate_model,
            hf_configured=hf_ok,
            hf_image_model=settings.hf_image_model,
            local_checkpoint_loaded=ckpt_ok,
            controlnet_available=cn_ok,
            pix2pix_checkpoint_path=settings.pix2pix_checkpoint_path,
            photoreal_ai_ready=photoreal_ready,
            torch_device=self.local.device_name,
            active_engine_description=desc,
        )

    def resolve_engine(self, requested: EngineChoice):
        choice = settings.default_engine if requested == "auto" else requested

        if choice == "auto":
            if self.openai.is_available():
                return self.openai
            if self.replicate.is_available():
                return self.replicate
            if self.huggingface.is_available():
                return self.huggingface
            if self.gemini.is_available():
                return self.gemini
            if self.controlnet.is_available():
                return self.controlnet
            return self.local

        if choice == "controlnet":
            if not self.controlnet.is_available():
                raise ValueError("Local ControlNet requires 'diffusers' and 'peft' packages.")
            return self.controlnet

        if choice == "gemini":
            if not self.gemini.is_available():
                raise ValueError("Gemini engine selected, but GEMINI_API_KEY is not configured.")
            return self.gemini

        if choice == "openai":
            if not self.openai.is_available():
                raise ValueError("OpenAI engine selected, but OPENAI_API_KEY is not configured.")
            return self.openai

        if choice == "replicate":
            if not self.replicate.is_available():
                raise ValueError("Replicate engine selected, but REPLICATE_API_TOKEN is not configured.")
            return self.replicate

        if choice == "huggingface":
            if not self.huggingface.is_available():
                raise ValueError("Hugging Face engine selected, but HF_TOKEN is not configured.")
            return self.huggingface

        return self.local

    def render(
        self,
        sketch: Image.Image,
        config: RenderConfigPayload,
        prompt: str,
    ) -> tuple[Image.Image, str, str, bool]:
        engine = self.resolve_engine(config.engine)
        try:
            output = engine.render(sketch, config, prompt)
            return output, engine.name, engine.mode_label, engine.is_photoreal_ai
        except Exception as exc:
            err_msg = str(exc).lower()
            is_quota_or_network = any(
                token in err_msg
                for token in (
                    "429",
                    "quota",
                    "resource_exhausted",
                    "11001",
                    "getaddrinfo",
                    "name resolution",
                    "connecterror",
                    "connection error",
                    "timed out",
                    "timeout",
                    "network",
                    "dns",
                    "unreachable",
                    "503",
                )
            )
            # In Auto mode, if a cloud engine hits quota/billing or offline/DNS failure
            # and Local ControlNet diffusion is available, seamlessly fall back to Local ControlNet.
            if (
                config.engine == "auto"
                and engine is not self.controlnet
                and engine is not self.local
                and self.controlnet.is_available()
                and is_quota_or_network
            ):
                output = self.controlnet.render(sketch, config, prompt)
                is_offline = any(
                    t in err_msg for t in ("11001", "getaddrinfo", "connect", "dns", "network", "unreachable")
                )
                label = (
                    f"{self.controlnet.mode_label} (Offline Fallback)"
                    if is_offline
                    else (
                        f"{self.controlnet.mode_label} + Gemini Flash Vision"
                        if self.gemini.is_available()
                        else self.controlnet.mode_label
                    )
                )
                return output, self.controlnet.name, label, True
            raise


engine_router = EngineRouter()

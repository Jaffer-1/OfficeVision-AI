"""Local PyTorch Pix2Pix + Clean Offline Structural Shading Preview."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

from ..config import settings
from ..schemas import RenderConfigPayload
from .base import FLOORING_OPTIONS, LIGHTING, STYLES


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    hex_color = hex_color.lstrip("#")
    return (
        int(hex_color[0:2], 16),
        int(hex_color[2:4], 16),
        int(hex_color[4:6], 16),
    )


def _box_blur_np(arr: np.ndarray, radius: int) -> np.ndarray:
    """Fast separable box blur using cumulative sums on a 2D float32 array."""
    k = radius * 2 + 1
    pad_y = np.pad(arr, ((radius, radius), (0, 0)), mode="reflect")
    csum_y = np.cumsum(np.pad(pad_y, ((1, 0), (0, 0)), mode="constant"), axis=0)
    blur_y = (csum_y[k:] - csum_y[:-k]) / k

    pad_x = np.pad(blur_y, ((0, 0), (radius, radius)), mode="reflect")
    csum_x = np.cumsum(np.pad(pad_x, ((0, 0), (1, 0)), mode="constant"), axis=1)
    return (csum_x[:, k:] - csum_x[:, :-k]) / k


class LocalPix2PixEngine:
    """
    Runs local image-to-image translation:
      1. If a trained PyTorch UNetGenerator checkpoint is configured, lazy-loads PyTorch
         and runs the UNetGenerator forward pass.
      2. Otherwise runs a clean edge-aware architectural shading preview (no heavy sepia cast
         or arbitrary color blobs) while signaling `is_photoreal_ai = False`.
    """

    def __init__(self) -> None:
        self._torch: Any = None
        self._device: Any = None
        self._model: Any = None
        self._loaded_ckpt: str = ""

    @property
    def device_name(self) -> str:
        if self._device is not None:
            return str(self._device).upper()
        return "CPU (PyTorch Ready)"

    def has_checkpoint(self) -> bool:
        path = settings.pix2pix_checkpoint_path
        return bool(path and Path(path).is_file())

    @property
    def is_photoreal_ai(self) -> bool:
        return self.has_checkpoint()

    @property
    def name(self) -> str:
        return "local-pix2pix-unet" if self.has_checkpoint() else "local-structural-preview"

    @property
    def mode_label(self) -> str:
        if self.has_checkpoint():
            return f"Local PyTorch Pix2Pix ({self.device_name})"
        return "Offline Structural Preview (Connect AI Key for Photoreal)"

    def _load_model_if_needed(self) -> Optional[Any]:
        ckpt_path = settings.pix2pix_checkpoint_path
        if not ckpt_path or not Path(ckpt_path).is_file():
            self._model = None
            self._loaded_ckpt = ""
            return None

        if self._model is not None and self._loaded_ckpt == ckpt_path:
            return self._model

        import torch
        from ml.model import UNetGenerator

        self._torch = torch
        self._device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        model = UNetGenerator().to(self._device)
        checkpoint = torch.load(ckpt_path, map_location=self._device, weights_only=True)
        state = checkpoint.get("generator", checkpoint)
        model.load_state_dict(state)
        model.eval()
        self._model = model
        self._loaded_ckpt = ckpt_path
        return self._model

    def _run_unet(self, sketch: Image.Image) -> Image.Image:
        assert self._model is not None and self._torch is not None
        torch = self._torch
        orig_size = sketch.size
        resized = sketch.convert("RGB").resize((256, 256), Image.Resampling.BICUBIC)
        arr = np.asarray(resized, dtype=np.float32) / 127.5 - 1.0
        tensor = torch.from_numpy(arr).permute(2, 0, 1).unsqueeze(0).to(self._device)

        with torch.no_grad():
            out = self._model(tensor).squeeze(0).clamp(-1.0, 1.0)

        out_np = ((out.permute(1, 2, 0).cpu().numpy() + 1.0) * 127.5).astype(np.uint8)
        return Image.fromarray(out_np).resize(orig_size, Image.Resampling.LANCZOS)

    def _synthesize_architectural_preview(
        self, sketch: Image.Image, config: RenderConfigPayload
    ) -> Image.Image:
        """
        Clean edge-aware architectural color & ambient-occlusion shading pass.
        Avoids heavy monochrome sepia washes or misplaced color blobs.
        """
        rgb = sketch.convert("RGB")
        w, h = rgb.size
        gray = np.asarray(rgb.convert("L"), dtype=np.float32) / 255.0

        # Smooth tonal regions vs structural linework
        ink = np.clip(1.0 - gray, 0.0, 1.0)
        ao_local = _box_blur_np(ink, radius=5)
        ao_wide = _box_blur_np(ink, radius=18)

        style = STYLES.get(config.style_id, STYLES["modern-oak-glass"])
        lighting = LIGHTING.get(config.lighting_id, LIGHTING["golden-hour"])
        floor_opt = FLOORING_OPTIONS.get(config.flooring, FLOORING_OPTIONS["warm-oak"])

        floor_rgb = np.array(_hex_to_rgb(floor_opt.palette[0]), dtype=np.float32)
        wall_rgb = np.array(style.wall_rgb, dtype=np.float32)
        ceiling_rgb = np.array(style.ceiling_rgb, dtype=np.float32)
        wood_rgb = np.array(style.wood_rgb, dtype=np.float32)
        glow_rgb = np.array(lighting.glow_rgb, dtype=np.float32)

        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        yn = yy / max(h - 1, 1)
        xn = xx / max(w - 1, 1)

        # Gentle vertical architectural zones: bright matte ceiling -> neutral wall -> warm floor
        ceiling_w = np.clip((0.26 - yn) / 0.14, 0.0, 1.0)
        floor_w = np.clip((yn - 0.64) / 0.16, 0.0, 1.0)
        wall_w = np.clip(1.0 - ceiling_w - floor_w, 0.0, 1.0)

        base = (
            ceiling_rgb[None, None, :] * ceiling_w[:, :, None]
            + wall_rgb[None, None, :] * wall_w[:, :, None]
            + floor_rgb[None, None, :] * floor_w[:, :, None]
        )

        # Warm wood/furniture tone strictly guided by dense foreground/midground ink regions
        furniture_mask = np.clip(ao_local * 2.6, 0.0, 0.85) * np.clip((yn - 0.22) / 0.25, 0.0, 1.0)
        base = base * (1.0 - furniture_mask[:, :, None]) + wood_rgb[None, None, :] * furniture_mask[:, :, None]

        # Subtle daylight window lift where upper-center sketch is open & unshaded
        open_light = np.clip(1.0 - ao_wide * 3.0, 0.0, 1.0) * np.exp(-((yn - 0.42) ** 2) / 0.05) * np.exp(-((xn - 0.5) ** 2) / 0.18)
        base = base * (1.0 - 0.28 * open_light[:, :, None]) + glow_rgb[None, None, :] * (0.28 * open_light[:, :, None])

        # Soft architectural ambient occlusion without darkening the whole frame
        ao_factor = np.clip(1.0 - ao_wide * 0.38 - ao_local * 0.18, 0.58, 1.0)
        base *= ao_factor[:, :, None]

        # Preserve crisp architectural lines scaled gently by structure_fidelity
        line_weight = 0.35 + 0.35 * config.structure_fidelity
        base *= (1.0 - line_weight * np.clip(ink * 1.15, 0.0, 1.0)[:, :, None])

        tint = np.array(lighting.tint_rgb, dtype=np.float32)
        base *= tint[None, None, :]

        rendered = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), mode="RGB")
        rendered = ImageEnhance.Contrast(rendered).enhance(lighting.contrast)
        rendered = ImageEnhance.Sharpness(rendered).enhance(1.08)
        return rendered

    def render(self, sketch: Image.Image, config: RenderConfigPayload, prompt: str) -> Image.Image:
        model = self._load_model_if_needed()
        if model is not None:
            unet_out = self._run_unet(sketch)
            preview_out = self._synthesize_architectural_preview(sketch, config)
            alpha = float(np.clip(1.0 - config.structure_fidelity * 0.35, 0.45, 0.85))
            return Image.blend(preview_out, unet_out, alpha=alpha)

        return self._synthesize_architectural_preview(sketch, config)

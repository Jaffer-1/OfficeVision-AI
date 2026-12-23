"""Paired sketch-to-photoreal office dataset loader for Pix2Pix training."""

from __future__ import annotations

from pathlib import Path
from typing import Tuple

import numpy as np
from PIL import Image, ImageFilter, ImageOps
import torch
from torch.utils.data import Dataset


class PairedOfficeDataset(Dataset):
    """Loads paired (sketch, photoreal_render) images or synthesizes edge sketches from renders."""

    def __init__(
        self,
        root_dir: str | Path,
        image_size: int = 256,
        augment: bool = True,
    ) -> None:
        self.root_dir = Path(root_dir)
        self.image_size = image_size
        self.augment = augment

        self.sketch_dir = self.root_dir / "sketches"
        self.render_dir = self.root_dir / "renders"

        exts = {".png", ".jpg", ".jpeg", ".webp"}
        if self.render_dir.exists():
            self.render_paths = sorted(
                p for p in self.render_dir.iterdir() if p.suffix.lower() in exts
            )
        else:
            self.render_paths = sorted(
                p for p in self.root_dir.iterdir() if p.suffix.lower() in exts
            ) if self.root_dir.exists() else []

    def __len__(self) -> int:
        return len(self.render_paths)

    def _to_sketch(self, render_img: Image.Image) -> Image.Image:
        gray = ImageOps.grayscale(render_img)
        edges = gray.filter(ImageFilter.FIND_EDGES)
        inverted = ImageOps.invert(edges)
        return inverted.convert("RGB")

    def _to_tensor(self, img: Image.Image) -> torch.Tensor:
        arr = np.asarray(img, dtype=np.float32) / 127.5 - 1.0
        return torch.from_numpy(arr).permute(2, 0, 1)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor]:
        render_path = self.render_paths[idx]
        render_img = Image.open(render_path).convert("RGB").resize(
            (self.image_size, self.image_size), Image.Resampling.BICUBIC
        )

        paired_sketch = self.sketch_dir / render_path.name
        if paired_sketch.exists():
            sketch_img = Image.open(paired_sketch).convert("RGB").resize(
                (self.image_size, self.image_size), Image.Resampling.BICUBIC
            )
        else:
            sketch_img = self._to_sketch(render_img)

        if self.augment and np.random.rand() > 0.5:
            sketch_img = ImageOps.mirror(sketch_img)
            render_img = ImageOps.mirror(render_img)

        return self._to_tensor(sketch_img), self._to_tensor(render_img)

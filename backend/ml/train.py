"""Training script for OfficeVision AI Pix2Pix Sketch-to-Render U-Net."""

from __future__ import annotations

import argparse
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader

from .dataset import PairedOfficeDataset
from .model import PatchGANDiscriminator, UNetGenerator


def sobel_edge_loss(pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    """Enforces structural wall/furniture edge consistency between generated and target renders."""
    kx = torch.tensor([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=pred.dtype, device=pred.device)
    ky = torch.tensor([[-1, -2, -1], [0, 0, 0], [1, 2, 1]], dtype=pred.dtype, device=pred.device)
    kx = kx.view(1, 1, 3, 3)
    ky = ky.view(1, 1, 3, 3)

    pred_gray = pred.mean(dim=1, keepdim=True)
    targ_gray = target.mean(dim=1, keepdim=True)

    gx_p, gy_p = F.conv2d(pred_gray, kx, padding=1), F.conv2d(pred_gray, ky, padding=1)
    gx_t, gy_t = F.conv2d(targ_gray, kx, padding=1), F.conv2d(targ_gray, ky, padding=1)
    return F.l1_loss(torch.abs(gx_p) + torch.abs(gy_p), torch.abs(gx_t) + torch.abs(gy_t))


def train(args: argparse.Namespace) -> None:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    dataset = PairedOfficeDataset(args.data_dir, image_size=args.image_size, augment=True)
    if len(dataset) == 0:
        raise ValueError(f"No training images found in {args.data_dir}")

    loader = DataLoader(dataset, batch_size=args.batch_size, shuffle=True, num_workers=0)

    gen = UNetGenerator().to(device)
    disc = PatchGANDiscriminator().to(device)

    opt_g = torch.optim.Adam(gen.parameters(), lr=args.lr, betas=(0.5, 0.999))
    opt_d = torch.optim.Adam(disc.parameters(), lr=args.lr, betas=(0.5, 0.999))

    bce_loss = nn.BCEWithLogitsLoss()
    l1_loss = nn.L1Loss()

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    for epoch in range(1, args.epochs + 1):
        gen.train()
        disc.train()
        epoch_g_loss = 0.0
        epoch_d_loss = 0.0

        for sketch, target in loader:
            sketch, target = sketch.to(device), target.to(device)

            # 1. Train Discriminator
            opt_d.zero_grad()
            with torch.no_grad():
                fake = gen(sketch)
            real_logits = disc(sketch, target)
            fake_logits = disc(sketch, fake)
            loss_d = 0.5 * (
                bce_loss(real_logits, torch.ones_like(real_logits))
                + bce_loss(fake_logits, torch.zeros_like(fake_logits))
            )
            loss_d.backward()
            opt_d.step()

            # 2. Train Generator (Adversarial + L1 + Sobel Structure Consistency)
            opt_g.zero_grad()
            fake = gen(sketch)
            pred_logits = disc(sketch, fake)
            loss_adv = bce_loss(pred_logits, torch.ones_like(pred_logits))
            loss_pix = l1_loss(fake, target) * 100.0
            loss_edge = sobel_edge_loss(fake, target) * 15.0
            loss_g = loss_adv + loss_pix + loss_edge
            loss_g.backward()
            opt_g.step()

            epoch_g_loss += float(loss_g.item())
            epoch_d_loss += float(loss_d.item())

        n_batches = max(len(loader), 1)
        print(
            f"Epoch [{epoch}/{args.epochs}] "
            f"G_loss={epoch_g_loss / n_batches:.4f} D_loss={epoch_d_loss / n_batches:.4f}"
        )

        if epoch % args.save_every == 0 or epoch == args.epochs:
            ckpt_path = out_dir / f"officevision_pix2pix_ep{epoch}.pt"
            torch.save({"generator": gen.state_dict(), "epoch": epoch}, ckpt_path)
            print(f"Saved checkpoint: {ckpt_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train OfficeVision AI Pix2Pix model")
    parser.add_argument("--data-dir", type=str, required=True)
    parser.add_argument("--output-dir", type=str, default="checkpoints")
    parser.add_argument("--image-size", type=int, default=256)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--lr", type=float, default=2e-4)
    parser.add_argument("--save-every", type=int, default=10)
    train(parser.parse_args())

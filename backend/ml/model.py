"""Pix2Pix U-Net Generator & PatchGAN Discriminator for Sketch-to-Office Translation."""

from __future__ import annotations

import torch
import torch.nn as nn


class UNetDown(nn.Module):
    """Encoder downsampling block for Pix2Pix U-Net."""

    def __init__(self, in_channels: int, out_channels: int, normalize: bool = True, dropout: float = 0.0) -> None:
        super().__init__()
        layers: list[nn.Module] = [
            nn.Conv2d(in_channels, out_channels, kernel_size=4, stride=2, padding=1, bias=not normalize)
        ]
        if normalize:
            layers.append(nn.InstanceNorm2d(out_channels, affine=True))
        layers.append(nn.LeakyReLU(0.2, inplace=True))
        if dropout > 0.0:
            layers.append(nn.Dropout(dropout))
        self.block = nn.Sequential(*layers)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.block(x)


class UNetUp(nn.Module):
    """Decoder upsampling block with skip concatenation."""

    def __init__(self, in_channels: int, out_channels: int, dropout: float = 0.0) -> None:
        super().__init__()
        layers: list[nn.Module] = [
            nn.ConvTranspose2d(in_channels, out_channels, kernel_size=4, stride=2, padding=1, bias=False),
            nn.InstanceNorm2d(out_channels, affine=True),
            nn.ReLU(inplace=True),
        ]
        if dropout > 0.0:
            layers.append(nn.Dropout(dropout))
        self.block = nn.Sequential(*layers)

    def forward(self, x: torch.Tensor, skip: torch.Tensor) -> torch.Tensor:
        x = self.block(x)
        return torch.cat((x, skip), dim=1)


class UNetGenerator(nn.Module):
    """8-stage U-Net generator translating 256x256/512x512 office sketches into RGB renders."""

    def __init__(self, in_channels: int = 3, out_channels: int = 3, base_features: int = 64) -> None:
        super().__init__()
        f = base_features
        self.down1 = UNetDown(in_channels, f, normalize=False)
        self.down2 = UNetDown(f, f * 2)
        self.down3 = UNetDown(f * 2, f * 4)
        self.down4 = UNetDown(f * 4, f * 8, dropout=0.2)
        self.down5 = UNetDown(f * 8, f * 8, dropout=0.2)
        self.down6 = UNetDown(f * 8, f * 8, dropout=0.2)
        self.down7 = UNetDown(f * 8, f * 8, dropout=0.2)
        self.down8 = UNetDown(f * 8, f * 8, normalize=False, dropout=0.2)

        self.up1 = UNetUp(f * 8, f * 8, dropout=0.5)
        self.up2 = UNetUp(f * 16, f * 8, dropout=0.5)
        self.up3 = UNetUp(f * 16, f * 8, dropout=0.5)
        self.up4 = UNetUp(f * 16, f * 8)
        self.up5 = UNetUp(f * 16, f * 4)
        self.up6 = UNetUp(f * 8, f * 2)
        self.up7 = UNetUp(f * 4, f)

        self.final = nn.Sequential(
            nn.Upsample(scale_factor=2, mode="bilinear", align_corners=False),
            nn.ZeroPad2d((1, 0, 1, 0)),
            nn.Conv2d(f * 2, out_channels, kernel_size=4, padding=1),
            nn.Tanh(),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        d1 = self.down1(x)
        d2 = self.down2(d1)
        d3 = self.down3(d2)
        d4 = self.down4(d3)
        d5 = self.down5(d4)
        d6 = self.down6(d5)
        d7 = self.down7(d6)
        d8 = self.down8(d7)

        u1 = self.up1(d8, d7)
        u2 = self.up2(u1, d6)
        u3 = self.up3(u2, d5)
        u4 = self.up4(u3, d4)
        u5 = self.up5(u4, d3)
        u6 = self.up6(u5, d2)
        u7 = self.up7(u6, d1)
        return self.final(u7)


class PatchGANDiscriminator(nn.Module):
    """70x70 PatchGAN discriminator scoring local photorealism of (sketch, render) pairs."""

    def __init__(self, in_channels: int = 6, base_features: int = 64) -> None:
        super().__init__()
        f = base_features
        self.net = nn.Sequential(
            nn.Conv2d(in_channels, f, kernel_size=4, stride=2, padding=1),
            nn.LeakyReLU(0.2, inplace=True),
            nn.Conv2d(f, f * 2, kernel_size=4, stride=2, padding=1, bias=False),
            nn.InstanceNorm2d(f * 2, affine=True),
            nn.LeakyReLU(0.2, inplace=True),
            nn.Conv2d(f * 2, f * 4, kernel_size=4, stride=2, padding=1, bias=False),
            nn.InstanceNorm2d(f * 4, affine=True),
            nn.LeakyReLU(0.2, inplace=True),
            nn.Conv2d(f * 4, f * 8, kernel_size=4, stride=1, padding=1, bias=False),
            nn.InstanceNorm2d(f * 8, affine=True),
            nn.LeakyReLU(0.2, inplace=True),
            nn.Conv2d(f * 8, 1, kernel_size=4, stride=1, padding=1),
        )

    def forward(self, sketch: torch.Tensor, render: torch.Tensor) -> torch.Tensor:
        return self.net(torch.cat((sketch, render), dim=1))

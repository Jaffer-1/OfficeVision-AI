"""Shared presets, architectural prompt builder, and engine abstractions."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol
from PIL import Image

from ..schemas import PresetOption, PresetsCatalog, RenderConfigPayload


@dataclass(frozen=True)
class StyleDefinition:
    id: str
    label: str
    subtitle: str
    palette: list[str]
    prompt_fragment: str
    wall_rgb: tuple[int, int, int]
    ceiling_rgb: tuple[int, int, int]
    accent_rgb: tuple[int, int, int]
    wood_rgb: tuple[int, int, int]


@dataclass(frozen=True)
class LightingDefinition:
    id: str
    label: str
    subtitle: str
    palette: list[str]
    prompt_fragment: str
    tint_rgb: tuple[float, float, float]
    glow_rgb: tuple[int, int, int]
    contrast: float


STYLES: dict[str, StyleDefinition] = {
    "modern-oak-glass": StyleDefinition(
        id="modern-oak-glass",
        label="Modern Oak & Glass",
        subtitle="Rich walnut/oak millwork, LED-backlit shelving, black-steel glass partitions",
        palette=["#9E6B43", "#23272A", "#EAE5DC", "#4B7F52"],
        prompt_fragment=(
            "luxury contemporary corporate office interior with rich walnut and warm oak wood millwork, "
            "warm LED cove backlighting along shelving and recessed tray ceilings, "
            "slim black-steel glass conference partitions, warm cognac leather guest chairs, "
            "black leather executive chair, woven textured area rug, matte neutral plaster walls, and lush indoor plants"
        ),
        wall_rgb=(224, 218, 208),
        ceiling_rgb=(234, 229, 220),
        accent_rgb=(56, 108, 72),
        wood_rgb=(156, 104, 62),
    ),
    "nordic-minimalist": StyleDefinition(
        id="nordic-minimalist",
        label="Nordic Minimalist",
        subtitle="Pale birch joinery, crisp alabaster walls, soft acoustic textiles",
        palette=["#E7DFD3", "#F4F3EF", "#A5B4A3", "#5F6B73"],
        prompt_fragment=(
            "Scandinavian minimalist workplace interior with pale ash wood desks and cabinetry, "
            "crisp alabaster matte walls, light grey acoustic felt panels, muted sage upholstery, "
            "and abundant clean natural daylight"
        ),
        wall_rgb=(238, 236, 231),
        ceiling_rgb=(242, 240, 236),
        accent_rgb=(112, 142, 118),
        wood_rgb=(208, 184, 152),
    ),
    "biophilic-studio": StyleDefinition(
        id="biophilic-studio",
        label="Biophilic Living Studio",
        subtitle="Living plant walls, cedar textures, organic daylight wellness focus",
        palette=["#3B7A57", "#B88A58", "#EFECE4", "#7CA982"],
        prompt_fragment=(
            "biophilic corporate design studio featuring vibrant indoor greenery, trailing pothos and ficus planters, "
            "warm cedar millwork, honed stone surfaces, and sunlit glass windows overlooking green trees and a city skyline"
        ),
        wall_rgb=(228, 228, 220),
        ceiling_rgb=(236, 234, 226),
        accent_rgb=(46, 124, 74),
        wood_rgb=(172, 122, 78),
    ),
    "industrial-loft": StyleDefinition(
        id="industrial-loft",
        label="Industrial Tech Loft",
        subtitle="Architectural concrete, warm linear LEDs, smoked steel & walnut",
        palette=["#54585E", "#9C6B43", "#2A2D32", "#D9A45B"],
        prompt_fragment=(
            "modern industrial tech office loft with smooth architectural concrete walls, "
            "suspended linear LED fixtures, dark walnut worktables, cognac leather seating, "
            "and smoked black steel-framed glass partitions"
        ),
        wall_rgb=(194, 192, 188),
        ceiling_rgb=(178, 178, 176),
        accent_rgb=(186, 128, 72),
        wood_rgb=(134, 92, 60),
    ),
    "executive-marble": StyleDefinition(
        id="executive-marble",
        label="Executive Marble & Brass",
        subtitle="Polished travertine floors, fluted walnut, brushed champagne brass",
        palette=["#D8CFC2", "#4E3B2B", "#C7A76C", "#1F262A"],
        prompt_fragment=(
            "high-end executive corporate suite with polished cream marble flooring with subtle reflections, "
            "fluted dark walnut shelving with integrated warm LED strips, brushed brass accents, "
            "tailored leather chairs, and panoramic skyline windows"
        ),
        wall_rgb=(224, 218, 208),
        ceiling_rgb=(236, 230, 220),
        accent_rgb=(184, 152, 88),
        wood_rgb=(118, 82, 54),
    ),
}

LIGHTING: dict[str, LightingDefinition] = {
    "golden-hour": LightingDefinition(
        id="golden-hour",
        label="Golden Hour Sunlight",
        subtitle="Warm late-afternoon sunbeams with recessed linear LEDs & shelf coves",
        palette=["#F7C57E", "#E59856", "#3E4A61"],
        prompt_fragment=(
            "warm architectural lighting with glowing 3000K recessed linear ceiling LED strips, "
            "warm perimeter tray-ceiling cove lighting, backlit bookshelf strips, and balanced natural daylight through the window"
        ),
        tint_rgb=(1.02, 0.99, 0.94),
        glow_rgb=(255, 228, 182),
        contrast=1.06,
    ),
    "natural-daylight": LightingDefinition(
        id="natural-daylight",
        label="Crisp Natural Daylight",
        subtitle="Bright 5000K sky illumination, true-to-life material color",
        palette=["#F4F8FB", "#CBE0F2", "#7C93A6"],
        prompt_fragment=(
            "bright crisp natural daylight through clear skyline windows showing blue sky and green trees, "
            "balanced 4500K recessed ceiling illumination, crisp reflections on glass partitions and polished floors"
        ),
        tint_rgb=(0.99, 1.0, 1.02),
        glow_rgb=(238, 246, 255),
        contrast=1.04,
    ),
    "warm-evening": LightingDefinition(
        id="warm-evening",
        label="Warm Architectural Evening",
        subtitle="Dusk skyline outside, glowing recessed ceiling coves inside",
        palette=["#F2B872", "#31425E", "#192233"],
        prompt_fragment=(
            "architectural twilight ambiance with deep blue dusk skyline outside the windows, "
            "glowing warm 2700K linear ceiling coves, illuminated shelving, and soft dramatic shadows"
        ),
        tint_rgb=(1.02, 0.97, 0.91),
        glow_rgb=(255, 210, 152),
        contrast=1.08,
    ),
    "soft-studio": LightingDefinition(
        id="soft-studio",
        label="Soft Diffused Studio",
        subtitle="Balanced architectural presentation lighting for material review",
        palette=["#EFECE6", "#D9D4CA", "#8F8A82"],
        prompt_fragment=(
            "soft diffused architectural photography lighting, gentle global illumination, "
            "clean material legibility for corporate stakeholder design review"
        ),
        tint_rgb=(1.0, 1.0, 0.99),
        glow_rgb=(248, 245, 240),
        contrast=1.03,
    ),
}

FLOORING_OPTIONS: dict[str, PresetOption] = {
    "warm-oak": PresetOption(
        id="warm-oak",
        label="Warm Plank Oak",
        subtitle="Wide-plank matte European oak hardwood with woven area rug",
        palette=["#B88D5E", "#9C7146"],
    ),
    "acoustic-carpet": PresetOption(
        id="acoustic-carpet",
        label="Acoustic Carpet Tile",
        subtitle="Low-pile architectural charcoal & warm grey weave",
        palette=["#7D7C78", "#5E5D5A"],
    ),
    "terrazzo-concrete": PresetOption(
        id="terrazzo-concrete",
        label="Polished Marble / Terrazzo",
        subtitle="Honed light marble/terrazzo with subtle specular floor reflections",
        palette=["#D2CCC2", "#B2ABA0"],
    ),
}

PARTITION_OPTIONS: dict[str, PresetOption] = {
    "black-steel-glass": PresetOption(
        id="black-steel-glass",
        label="Black-Framed Glass",
        subtitle="Slim matte black anodized aluminum mullions with clear acoustic glass",
        palette=["#24272B", "#C8DCE6"],
    ),
    "frameless-glass": PresetOption(
        id="frameless-glass",
        label="Frameless Acoustic Glass",
        subtitle="Minimalist butt-jointed glass walls with subtle reflections",
        palette=["#DCE8EE", "#98B0BC"],
    ),
    "timber-slats": PresetOption(
        id="timber-slats",
        label="Acoustic Timber Slats",
        subtitle="Vertical oak acoustic fin screens paired with glass",
        palette=["#B58654", "#D9C3A8"],
    ),
}


def get_presets_catalog() -> PresetsCatalog:
    return PresetsCatalog(
        styles=[
            PresetOption(id=s.id, label=s.label, subtitle=s.subtitle, palette=s.palette)
            for s in STYLES.values()
        ],
        lighting=[
            PresetOption(id=l.id, label=l.label, subtitle=l.subtitle, palette=l.palette)
            for l in LIGHTING.values()
        ],
        flooring=list(FLOORING_OPTIONS.values()),
        partitions=list(PARTITION_OPTIONS.values()),
    )


def build_architectural_prompt(cfg: RenderConfigPayload) -> str:
    """Builds a structured photorealistic image-to-image translation prompt."""
    style = STYLES.get(cfg.style_id, STYLES["modern-oak-glass"])
    lighting = LIGHTING.get(cfg.lighting_id, LIGHTING["golden-hour"])
    floor = FLOORING_OPTIONS.get(cfg.flooring, FLOORING_OPTIONS["warm-oak"])
    partition = PARTITION_OPTIONS.get(cfg.partition_type, PARTITION_OPTIONS["black-steel-glass"])

    greenery_phrase = {
        "low": "minimal restrained indoor potted plants",
        "medium": "vibrant realistic potted indoor greenery and shelf plants",
        "high": "abundant lush biophilic indoor plants, trailing foliage, and planters",
    }[cfg.greenery_level]

    fidelity_phrase = (
        "Strictly preserve the exact camera perspective, room proportions, ceiling geometry, window frames, "
        "partitions, shelving, desks, chairs, and every object placement from the input architectural sketch."
        if cfg.structure_fidelity >= 0.7
        else "Follow the core room layout, perspective, and furniture zones from the input sketch."
    )

    extra = f" Additional designer notes: {cfg.custom_notes.strip()}." if cfg.custom_notes.strip() else ""

    return (
        "Transform this black-and-white architectural office sketch into a 100% photorealistic interior photograph "
        "worthy of Architectural Digest. Completely remove all pencil lines, ink outlines, cross-hatching, and white drawing paper; "
        "replace every drawn element with realistic physical materials, real-world textures, natural shadows, and global illumination. "
        f"{fidelity_phrase} "
        f"Design style: {style.prompt_fragment}. "
        f"Flooring: {floor.label} ({floor.subtitle}). "
        f"Partitions: {partition.label} ({partition.subtitle}). "
        f"Greenery: {greenery_phrase}. "
        f"Lighting atmosphere: {lighting.prompt_fragment}. "
        "Through any exterior windows, render a crisp realistic daytime cityscape with green trees and soft sky. "
        "Inside glass partitions, render realistic depth, subtle glass reflections, and warm overhead fixtures. "
        f"Shot on a full-frame 24mm tilt-shift architectural lens, f/8, realistic PBR materials, ultra-clean photorealism "
        f"(detail level {cfg.photorealism}/10).{extra}"
    )


class RenderEngine(Protocol):
    name: str
    mode_label: str
    is_photoreal_ai: bool

    def render(self, sketch: Image.Image, config: RenderConfigPayload, prompt: str) -> Image.Image:
        ...

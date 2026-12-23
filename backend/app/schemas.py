"""Pydantic schemas for OfficeVision AI API requests and responses."""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field

EngineChoice = Literal["auto", "controlnet", "gemini", "openai", "replicate", "huggingface", "local"]
ApprovalStatus = Literal["draft", "in_review", "approved", "changes_requested"]


class RenderConfigPayload(BaseModel):
    style_id: str = Field(default="modern-oak-glass", description="Architectural design preset ID")
    lighting_id: str = Field(default="golden-hour", description="Lighting atmosphere preset ID")
    flooring: str = Field(default="warm-oak", description="Flooring material selection")
    partition_type: str = Field(default="black-steel-glass", description="Glass/wall partition style")
    greenery_level: Literal["low", "medium", "high"] = Field(default="medium")
    structure_fidelity: float = Field(default=0.85, ge=0.3, le=1.0)
    photorealism: int = Field(default=8, ge=1, le=10)
    seed: int = Field(default=42, ge=0, le=999999)
    custom_notes: str = Field(default="", max_length=600)
    project_name: str = Field(default="HQ Workplace Concept", max_length=120)
    engine: EngineChoice = Field(default="auto")


class RenderRequest(RenderConfigPayload):
    sketch_base64: str = Field(..., description="Base64-encoded PNG/JPEG/WEBP office sketch")
    sample_id: Optional[str] = Field(default=None, description="Optional sample identifier")


class RenderMetrics(BaseModel):
    edge_preservation: float = Field(..., description="0-100 structural line alignment score")
    structural_fidelity: float = Field(..., description="0-100 multi-scale layout similarity")
    dynamic_range: float = Field(..., description="0-100 tonal contrast balance")
    color_richness: float = Field(..., description="0-100 material color richness")
    inference_ms: int = Field(..., description="Render processing duration in milliseconds")


class PinComment(BaseModel):
    id: str
    render_id: str
    x_pct: float = Field(..., ge=0.0, le=100.0)
    y_pct: float = Field(..., ge=0.0, le=100.0)
    author: str
    role: str
    comment: str
    created_at: str


class CreateCommentRequest(BaseModel):
    x_pct: float = Field(..., ge=0.0, le=100.0)
    y_pct: float = Field(..., ge=0.0, le=100.0)
    author: str = Field(..., min_length=1, max_length=80)
    role: str = Field(default="Corporate Stakeholder", max_length=80)
    comment: str = Field(..., min_length=1, max_length=500)


class UpdateStatusRequest(BaseModel):
    status: ApprovalStatus
    reviewer: str = Field(default="Design Lead", max_length=80)


class RenderRecord(BaseModel):
    id: str
    project_name: str
    style_id: str
    style_label: str
    lighting_id: str
    lighting_label: str
    flooring: str
    partition_type: str
    greenery_level: str
    structure_fidelity: float
    photorealism: int
    seed: int
    custom_notes: str
    prompt_used: str
    engine_used: str
    engine_mode_label: str
    is_photoreal_ai: bool = True
    sketch_url: str
    render_url: str
    sketch_data_url: Optional[str] = None
    render_data_url: Optional[str] = None
    metrics: RenderMetrics
    status: ApprovalStatus
    reviewer: str
    created_at: str
    comments: list[PinComment] = Field(default_factory=list)


class SamplePreset(BaseModel):
    id: str
    title: str
    category: str
    description: str
    recommended_style: str
    recommended_lighting: str
    sketch_data_url: str


class PresetOption(BaseModel):
    id: str
    label: str
    subtitle: str
    palette: list[str]


class PresetsCatalog(BaseModel):
    styles: list[PresetOption]
    lighting: list[PresetOption]
    flooring: list[PresetOption]
    partitions: list[PresetOption]


class EngineSettingsUpdate(BaseModel):
    default_engine: Optional[EngineChoice] = None
    gemini_api_key: Optional[str] = None
    gemini_image_model: Optional[str] = None
    openai_api_key: Optional[str] = None
    openai_image_model: Optional[str] = None
    replicate_api_token: Optional[str] = None
    replicate_model: Optional[str] = None
    hf_token: Optional[str] = None
    hf_image_model: Optional[str] = None
    pix2pix_checkpoint_path: Optional[str] = None


class EngineStatusResponse(BaseModel):
    default_engine: EngineChoice
    gemini_configured: bool
    gemini_image_model: str
    openai_configured: bool
    openai_image_model: str
    replicate_configured: bool
    replicate_model: str
    hf_configured: bool
    hf_image_model: str
    local_checkpoint_loaded: bool
    controlnet_available: bool = False
    pix2pix_checkpoint_path: str
    photoreal_ai_ready: bool
    torch_device: str
    active_engine_description: str

export type EngineChoice =
  | "auto"
  | "controlnet"
  | "gemini"
  | "openai"
  | "replicate"
  | "huggingface"
  | "local";
export type ApprovalStatus = "draft" | "in_review" | "approved" | "changes_requested";
export type GreeneryLevel = "low" | "medium" | "high";

export interface PresetOption {
  id: string;
  label: string;
  subtitle: string;
  palette: string[];
}

export interface PresetsCatalog {
  styles: PresetOption[];
  lighting: PresetOption[];
  flooring: PresetOption[];
  partitions: PresetOption[];
}

export interface SamplePreset {
  id: string;
  title: string;
  category: string;
  description: string;
  recommended_style: string;
  recommended_lighting: string;
  sketch_data_url: string;
}

export interface RenderMetrics {
  edge_preservation: number;
  structural_fidelity: number;
  dynamic_range: number;
  color_richness: number;
  inference_ms: number;
}

export interface PinComment {
  id: string;
  render_id: string;
  x_pct: number;
  y_pct: number;
  author: string;
  role: string;
  comment: string;
  created_at: string;
}

export interface RenderRecord {
  id: string;
  project_name: string;
  style_id: string;
  style_label: string;
  lighting_id: string;
  lighting_label: string;
  flooring: string;
  partition_type: string;
  greenery_level: GreeneryLevel;
  structure_fidelity: number;
  photorealism: number;
  seed: number;
  custom_notes: string;
  prompt_used: string;
  engine_used: string;
  engine_mode_label: string;
  is_photoreal_ai: boolean;
  sketch_url: string;
  render_url: string;
  sketch_data_url?: string;
  render_data_url?: string;
  metrics: RenderMetrics;
  status: ApprovalStatus;
  reviewer: string;
  created_at: string;
  comments: PinComment[];
}

export interface RenderRequestPayload {
  sketch_base64: string;
  sample_id?: string | null;
  style_id: string;
  lighting_id: string;
  flooring: string;
  partition_type: string;
  greenery_level: GreeneryLevel;
  structure_fidelity: number;
  photorealism: number;
  seed: number;
  custom_notes: string;
  project_name: string;
  engine: EngineChoice;
}

export interface EngineStatusResponse {
  default_engine: EngineChoice;
  gemini_configured: boolean;
  gemini_image_model: string;
  openai_configured: boolean;
  openai_image_model: string;
  replicate_configured: boolean;
  replicate_model: string;
  hf_configured: boolean;
  hf_image_model: string;
  local_checkpoint_loaded: boolean;
  controlnet_available: boolean;
  pix2pix_checkpoint_path: string;
  photoreal_ai_ready: boolean;
  torch_device: string;
  active_engine_description: string;
}

export interface EngineSettingsUpdate {
  default_engine?: EngineChoice;
  gemini_api_key?: string;
  gemini_image_model?: string;
  openai_api_key?: string;
  openai_image_model?: string;
  replicate_api_token?: string;
  replicate_model?: string;
  hf_token?: string;
  hf_image_model?: string;
  pix2pix_checkpoint_path?: string;
}

import type {
  ApprovalStatus,
  EngineSettingsUpdate,
  EngineStatusResponse,
  PinComment,
  PresetsCatalog,
  RenderRecord,
  RenderRequestPayload,
  SamplePreset,
} from "../types";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) {
        message = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
      }
    } catch {
      // ignore non-json body
    }
    throw new Error(message);
  }

  return res.json() as Promise<T>;
}

export const api = {
  getPresets: () => request<PresetsCatalog>("/api/presets"),
  getSamples: () => request<SamplePreset[]>("/api/samples"),
  getEngineStatus: () => request<EngineStatusResponse>("/api/engine"),
  updateEngineSettings: (payload: EngineSettingsUpdate) =>
    request<EngineStatusResponse>("/api/engine", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  testEngineConnection: () =>
    request<{
      ok: boolean;
      provider: string;
      message: string;
      available_models: string[];
    }>("/api/engine/test", {
      method: "POST",
    }),
  renderSketch: (payload: RenderRequestPayload) =>
    request<RenderRecord>("/api/render", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  listRenders: () => request<RenderRecord[]>("/api/renders"),
  updateStatus: (renderId: string, status: ApprovalStatus, reviewer: string) =>
    request<RenderRecord>(`/api/renders/${renderId}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status, reviewer }),
    }),
  addComment: (
    renderId: string,
    payload: { x_pct: number; y_pct: number; author: string; role: string; comment: string }
  ) =>
    request<PinComment>(`/api/renders/${renderId}/comments`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  deleteRender: (renderId: string) =>
    request<{ deleted: boolean }>(`/api/renders/${renderId}`, {
      method: "DELETE",
    }),
};

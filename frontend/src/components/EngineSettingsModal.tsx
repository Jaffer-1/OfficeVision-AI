import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { CheckCircle2, Cpu, KeyRound, Loader2, X } from "lucide-react";
import { api } from "../services/api";
import type { EngineChoice, EngineSettingsUpdate, EngineStatusResponse } from "../types";
import { ThemedSelect, type SelectOptionItem } from "./ThemedSelect";

const STRATEGY_OPTIONS: SelectOptionItem[] = [
  { id: "auto", label: "Auto (Cloud Photoreal or Local ControlNet Diffusion)" },
  { id: "controlnet", label: "Local ControlNet Diffusion (100% Free, CPU/GPU)" },
  { id: "gemini", label: "Google Gemini Image (Requires Billing on Key)" },
  { id: "replicate", label: "Replicate ControlNet Scribble" },
  { id: "huggingface", label: "Hugging Face ControlNet Inference" },
  { id: "openai", label: "OpenAI Image Edit (gpt-image-1)" },
  { id: "local", label: "Fast Offline Structural Preview / Local Pix2Pix" },
];

interface EngineSettingsModalProps {
  open: boolean;
  status: EngineStatusResponse | null;
  onClose: () => void;
  onSave: (payload: EngineSettingsUpdate) => Promise<void>;
}

export function EngineSettingsModal({ open, status, onClose, onSave }: EngineSettingsModalProps) {
  const [defaultEngine, setDefaultEngine] = useState<EngineChoice>(
    status?.default_engine ?? "auto"
  );
  const [geminiKey, setGeminiKey] = useState("");
  const [geminiModel, setGeminiModel] = useState(
    status?.gemini_image_model ?? "gemini-2.5-flash-image"
  );
  const [replicateToken, setReplicateToken] = useState("");
  const [replicateModel, setReplicateModel] = useState(
    status?.replicate_model ??
      "jagilley/controlnet-scribble:435061a1b5a4c1e26740464bf786efdfa9cb3a3ac488595a2de23e143fdb0117"
  );
  const [hfToken, setHfToken] = useState("");
  const [hfModel, setHfModel] = useState(
    status?.hf_image_model ?? "lllyasviel/sd-controlnet-scribble"
  );
  const [openaiKey, setOpenaiKey] = useState("");
  const [openaiModel, setOpenaiModel] = useState(status?.openai_image_model ?? "gpt-image-1");
  const [checkpointPath, setCheckpointPath] = useState(status?.pix2pix_checkpoint_path ?? "");
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState<{
    ok: boolean;
    message: string;
    available_models: string[];
  } | null>(null);

  useEffect(() => {
    if (!status) return;
    setDefaultEngine(status.default_engine);
    setGeminiModel(status.gemini_image_model);
    setReplicateModel(status.replicate_model);
    setHfModel(status.hf_image_model);
    setOpenaiModel(status.openai_image_model);
    setCheckpointPath(status.pix2pix_checkpoint_path);
  }, [status]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload: EngineSettingsUpdate = {
        default_engine: defaultEngine,
        gemini_image_model: geminiModel,
        replicate_model: replicateModel,
        hf_image_model: hfModel,
        openai_image_model: openaiModel,
        pix2pix_checkpoint_path: checkpointPath,
      };
      if (geminiKey.trim()) payload.gemini_api_key = geminiKey.trim();
      if (replicateToken.trim()) payload.replicate_api_token = replicateToken.trim();
      if (hfToken.trim()) payload.hf_token = hfToken.trim();
      if (openaiKey.trim()) payload.openai_api_key = openaiKey.trim();
      await onSave(payload);
      setGeminiKey("");
      setReplicateToken("");
      setHfToken("");
      setOpenaiKey("");
      onClose();
    } finally {
      setSaving(false);
    }
  };

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.18 }}
          className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-[#11181C]/35 p-4 backdrop-blur-md"
        >
          <motion.div
            initial={{ opacity: 0, scale: 0.96, y: 10 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.97, y: 8 }}
            transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }}
            className="my-8 w-full max-w-xl rounded-2xl border border-white/90 bg-white/88 p-5 shadow-[0_28px_64px_-16px_rgba(17,24,28,0.28)] ring-1 ring-[#11181C]/[0.05] backdrop-blur-2xl"
          >
            <div className="mb-4 flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#E8F2ED] text-[#1F5E45]">
                  <Cpu className="h-4 w-4" />
                </div>
                <div>
                  <h3 className="font-display text-sm font-bold text-[#11181C]">
                    Connect Photoreal AI Rendering Engine
                  </h3>
                </div>
              </div>
              <button
                type="button"
                onClick={onClose}
                className="rounded-lg p-1.5 text-[#5C666E] transition hover:bg-[#F0F3EE]"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <form onSubmit={handleSubmit} className="space-y-3.5">
              <div>
                <label className="mb-1 block text-xs font-semibold text-[#354047]">
                  Default Engine Strategy
                </label>
                <ThemedSelect
                  value={defaultEngine}
                  options={STRATEGY_OPTIONS}
                  onChange={(v) => setDefaultEngine(v as EngineChoice)}
                />
              </div>

              {/* Google Gemini */}
              <div className="glass-subcard space-y-2 rounded-xl p-3">
                <div className="flex items-center justify-between">
                  <span className="flex items-center gap-1.5 text-xs font-bold text-[#11181C]">
                    <KeyRound className="h-3.5 w-3.5 text-[#1F5E45]" />
                    Google Gemini Image API
                  </span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                      status?.gemini_configured
                        ? "bg-emerald-50 text-emerald-700"
                        : "bg-slate-100 text-slate-600"
                    }`}
                  >
                    {status?.gemini_configured ? "Connected" : "Not Set"}
                  </span>
                </div>
                <input
                  type="password"
                  value={geminiKey}
                  onChange={(e) => setGeminiKey(e.target.value)}
                  placeholder={
                    status?.gemini_configured
                      ? "•••••••••••• (leave blank to keep current)"
                      : "Paste GEMINI_API_KEY"
                  }
                  className="w-full rounded-lg border border-[#DCE2DB] bg-white/85 px-2.5 py-1.5 text-xs outline-none focus:border-[#1F5E45]"
                />
                <input
                  type="text"
                  value={geminiModel}
                  onChange={(e) => setGeminiModel(e.target.value)}
                  placeholder="gemini-2.5-flash-image"
                  className="w-full rounded-lg border border-[#DCE2DB] bg-white/85 px-2.5 py-1.5 font-mono text-xs outline-none focus:border-[#1F5E45]"
                />
              </div>

              {/* Replicate ControlNet */}
              <div className="glass-subcard space-y-2 rounded-xl p-3">
                <div className="flex items-center justify-between">
                  <span className="flex items-center gap-1.5 text-xs font-bold text-[#11181C]">
                    <KeyRound className="h-3.5 w-3.5 text-[#C48B52]" />
                    Replicate ControlNet API (Optional)
                  </span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                      status?.replicate_configured
                        ? "bg-emerald-50 text-emerald-700"
                        : "bg-slate-100 text-slate-600"
                    }`}
                  >
                    {status?.replicate_configured ? "Connected" : "Not Set"}
                  </span>
                </div>
                <input
                  type="password"
                  value={replicateToken}
                  onChange={(e) => setReplicateToken(e.target.value)}
                  placeholder={
                    status?.replicate_configured
                      ? "•••••••••••• (leave blank to keep current)"
                      : "Paste REPLICATE_API_TOKEN"
                  }
                  className="w-full rounded-lg border border-[#DCE2DB] bg-white/85 px-2.5 py-1.5 text-xs outline-none focus:border-[#1F5E45]"
                />
                <input
                  type="text"
                  value={replicateModel}
                  onChange={(e) => setReplicateModel(e.target.value)}
                  className="w-full rounded-lg border border-[#DCE2DB] bg-white/85 px-2.5 py-1.5 font-mono text-xs outline-none focus:border-[#1F5E45]"
                />
              </div>

              {/* Hugging Face + OpenAI */}
              <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                <div className="glass-subcard space-y-1.5 rounded-xl p-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-[#11181C]">Hugging Face</span>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                        status?.hf_configured
                          ? "bg-emerald-50 text-emerald-700"
                          : "bg-slate-100 text-slate-600"
                      }`}
                    >
                      {status?.hf_configured ? "Connected" : "Not Set"}
                    </span>
                  </div>
                  <input
                    type="password"
                    value={hfToken}
                    onChange={(e) => setHfToken(e.target.value)}
                    placeholder="HF_TOKEN"
                    className="w-full rounded-lg border border-[#DCE2DB] bg-white/85 px-2.5 py-1.5 text-xs outline-none focus:border-[#1F5E45]"
                  />
                  <input
                    type="text"
                    value={hfModel}
                    onChange={(e) => setHfModel(e.target.value)}
                    className="w-full rounded-lg border border-[#DCE2DB] bg-white/85 px-2 py-1 font-mono text-[11px] outline-none focus:border-[#1F5E45]"
                  />
                </div>

                <div className="glass-subcard space-y-1.5 rounded-xl p-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-[#11181C]">OpenAI Image</span>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                        status?.openai_configured
                          ? "bg-emerald-50 text-emerald-700"
                          : "bg-slate-100 text-slate-600"
                      }`}
                    >
                      {status?.openai_configured ? "Connected" : "Not Set"}
                    </span>
                  </div>
                  <input
                    type="password"
                    value={openaiKey}
                    onChange={(e) => setOpenaiKey(e.target.value)}
                    placeholder="OPENAI_API_KEY"
                    className="w-full rounded-lg border border-[#DCE2DB] bg-white/85 px-2.5 py-1.5 text-xs outline-none focus:border-[#1F5E45]"
                  />
                  <input
                    type="text"
                    value={openaiModel}
                    onChange={(e) => setOpenaiModel(e.target.value)}
                    className="w-full rounded-lg border border-[#DCE2DB] bg-white/85 px-2 py-1 font-mono text-[11px] outline-none focus:border-[#1F5E45]"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-[#354047]">
                  Local PyTorch Pix2Pix Checkpoint (.pt, Optional)
                </label>
                <input
                  type="text"
                  value={checkpointPath}
                  onChange={(e) => setCheckpointPath(e.target.value)}
                  placeholder="e.g., backend/checkpoints/officevision_pix2pix_ep50.pt"
                  className="w-full rounded-xl border border-[#DCE2DB] bg-white/80 px-3 py-1.5 font-mono text-xs outline-none focus:border-[#1F5E45]"
                />
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 pt-2">
                <button
                  type="button"
                  disabled={testing || saving}
                  onClick={async () => {
                    setTesting(true);
                    setTestResult(null);
                    try {
                      const payload: EngineSettingsUpdate = {
                        default_engine: defaultEngine,
                        gemini_image_model: geminiModel,
                        replicate_model: replicateModel,
                        hf_image_model: hfModel,
                        openai_image_model: openaiModel,
                        pix2pix_checkpoint_path: checkpointPath,
                      };
                      if (geminiKey.trim()) payload.gemini_api_key = geminiKey.trim();
                      if (replicateToken.trim()) payload.replicate_api_token = replicateToken.trim();
                      if (hfToken.trim()) payload.hf_token = hfToken.trim();
                      if (openaiKey.trim()) payload.openai_api_key = openaiKey.trim();
                      await onSave(payload);
                      const res = await api.testEngineConnection();
                      setTestResult(res);
                    } catch (err) {
                      setTestResult({
                        ok: false,
                        message: err instanceof Error ? err.message : "Test failed",
                        available_models: [],
                      });
                    } finally {
                      setTesting(false);
                    }
                  }}
                  className="flex items-center gap-1.5 rounded-xl border border-[#1F5E45]/35 bg-[#EFF7F3]/90 px-3 py-2 text-xs font-semibold text-[#1F5E45] transition hover:bg-[#E2F1E9]"
                >
                  {testing ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  ) : (
                    <CheckCircle2 className="h-3.5 w-3.5" />
                  )}
                  Save &amp; Test Connection
                </button>

                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={onClose}
                    className="rounded-xl border border-[#DCE2DB] bg-white/80 px-4 py-2 text-xs font-semibold text-[#4D575F] transition hover:bg-white"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={saving}
                    className="rounded-xl bg-[#1F5E45] px-4 py-2 text-xs font-bold text-white shadow-xs transition hover:bg-[#184B37]"
                  >
                    {saving ? "Saving..." : "Save & Activate Engine"}
                  </button>
                </div>
              </div>

              {testResult && (
                <motion.div
                  initial={{ opacity: 0, y: 4 }}
                  animate={{ opacity: 1, y: 0 }}
                  className={`rounded-xl border p-3 text-xs ${
                    testResult.ok
                      ? "border-emerald-200 bg-emerald-50/90 text-emerald-900"
                      : "border-rose-200 bg-rose-50/90 text-rose-900"
                  }`}
                >
                  <div className="font-semibold">{testResult.message}</div>
                  {testResult.available_models.length > 0 && (
                    <div className="mt-1.5 flex flex-wrap gap-1">
                      {testResult.available_models.map((m) => (
                        <button
                          key={m}
                          type="button"
                          onClick={() => setGeminiModel(m)}
                          className="rounded bg-white px-2 py-0.5 font-mono text-[10px] font-semibold text-[#1F5E45] shadow-xs hover:bg-[#EFF7F3]"
                        >
                          {m}
                        </button>
                      ))}
                    </div>
                  )}
                </motion.div>
              )}
            </form>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

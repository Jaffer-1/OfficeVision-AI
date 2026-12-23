import { useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  CheckCircle2,
  Columns2,
  Download,
  Eye,
  MapPin,
  MessageSquarePlus,
  MoveHorizontal,
  SlidersHorizontal,
  X,
} from "lucide-react";
import type { ApprovalStatus, PinComment, RenderRecord } from "../types";
import { RenderPipelineBar } from "./RenderPipelineBar";

export type ViewportMode = "split" | "side-by-side" | "output" | "annotate";

interface ComparisonViewportProps {
  sketchUrl: string;
  renderRecord: RenderRecord | null;
  isRendering: boolean;
  pipelineStage: number;
  viewMode: ViewportMode;
  onViewModeChange: (mode: ViewportMode) => void;
  onAddPinComment: (
    renderId: string,
    payload: { x_pct: number; y_pct: number; author: string; role: string; comment: string }
  ) => Promise<void>;
  onUpdateStatus: (renderId: string, status: ApprovalStatus, reviewer: string) => Promise<void>;
}

const STATUS_BADGE: Record<ApprovalStatus, { label: string; cls: string }> = {
  draft: { label: "Draft", cls: "bg-slate-100/85 text-slate-700 border-slate-200/80" },
  in_review: {
    label: "In Stakeholder Review",
    cls: "bg-amber-50/90 text-amber-800 border-amber-200/80",
  },
  approved: {
    label: "Approved",
    cls: "bg-emerald-50/90 text-emerald-800 border-emerald-200/80",
  },
  changes_requested: {
    label: "Changes Requested",
    cls: "bg-rose-50/90 text-rose-800 border-rose-200/80",
  },
};

export function ComparisonViewport({
  sketchUrl,
  renderRecord,
  isRendering,
  pipelineStage,
  viewMode,
  onViewModeChange,
  onAddPinComment,
  onUpdateStatus,
}: ComparisonViewportProps) {
  const [splitPct, setSplitPct] = useState<number>(52);
  const [pendingPin, setPendingPin] = useState<{ x_pct: number; y_pct: number } | null>(null);
  const [author, setAuthor] = useState("Alex Morgan");
  const [role, setRole] = useState("Workplace Director");
  const [commentText, setCommentText] = useState("");
  const [savingPin, setSavingPin] = useState(false);

  const sliderBoxRef = useRef<HTMLDivElement | null>(null);
  const draggingRef = useRef(false);

  const outputSrc = renderRecord
    ? renderRecord.render_data_url ?? renderRecord.render_url
    : "";
  const inputSrc = renderRecord
    ? renderRecord.sketch_data_url ?? renderRecord.sketch_url
    : sketchUrl;

  const updateSliderFromPointer = (clientX: number) => {
    const el = sliderBoxRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const pct = Math.min(100, Math.max(0, ((clientX - rect.left) / rect.width) * 100));
    setSplitPct(pct);
  };

  const handleAnnotateClick = (e: React.MouseEvent<HTMLDivElement>) => {
    if (viewMode !== "annotate" || !renderRecord) return;
    const rect = e.currentTarget.getBoundingClientRect();
    const x_pct = Math.round(((e.clientX - rect.left) / rect.width) * 1000) / 10;
    const y_pct = Math.round(((e.clientY - rect.top) / rect.height) * 1000) / 10;
    setPendingPin({ x_pct, y_pct });
  };

  const submitPin = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!renderRecord || !pendingPin || !commentText.trim()) return;
    setSavingPin(true);
    try {
      await onAddPinComment(renderRecord.id, {
        x_pct: pendingPin.x_pct,
        y_pct: pendingPin.y_pct,
        author: author.trim() || "Corporate Stakeholder",
        role: role.trim() || "Stakeholder",
        comment: commentText.trim(),
      });
      setCommentText("");
      setPendingPin(null);
    } finally {
      setSavingPin(false);
    }
  };

  const handleDownload = () => {
    if (!outputSrc) return;
    const link = document.createElement("a");
    link.href = outputSrc;
    link.download = `${renderRecord?.project_name.replace(/\s+/g, "-").toLowerCase() ?? "officevision"}-render.png`;
    link.click();
  };

  const badge = renderRecord ? STATUS_BADGE[renderRecord.status] : null;

  return (
    <motion.section
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
      className="glass-panel space-y-3 rounded-2xl p-4"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <h2 className="font-display text-sm font-bold text-[#11181C]">
            2. Output: Photorealistic Office Render
          </h2>
          <AnimatePresence mode="wait">
            {badge && (
              <motion.span
                key={badge.label}
                initial={{ opacity: 0, scale: 0.92 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.92 }}
                transition={{ duration: 0.18 }}
                className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold backdrop-blur-sm ${badge.cls}`}
              >
                {badge.label}
              </motion.span>
            )}
          </AnimatePresence>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <div className="glass-pill-bar flex rounded-xl p-1 text-xs font-semibold">
            {(
              [
                { id: "split", label: "Slider", icon: SlidersHorizontal },
                { id: "side-by-side", label: "Side-by-Side", icon: Columns2 },
                { id: "output", label: "Photoreal", icon: Eye },
                { id: "annotate", label: "Pin Review", icon: MapPin },
              ] as const
            ).map(({ id, label, icon: Icon }) => {
              const active = viewMode === id;
              return (
                <button
                  key={id}
                  type="button"
                  disabled={!renderRecord && id !== "split"}
                  onClick={() => onViewModeChange(id)}
                  className={`relative flex items-center gap-1 rounded-lg px-2.5 py-1 transition disabled:opacity-40 ${
                    active ? "text-[#11181C]" : "text-[#5C666E] hover:text-[#11181C]"
                  }`}
                >
                  {active && (
                    <motion.span
                      layoutId="viewport-mode-pill"
                      transition={{ type: "spring", stiffness: 450, damping: 35 }}
                      className="absolute inset-0 rounded-lg border border-white/90 bg-white/95 shadow-xs"
                    />
                  )}
                  <Icon className="relative z-10 h-3.5 w-3.5 text-[#1F5E45]" />
                  <span className="relative z-10 hidden sm:inline">{label}</span>
                </button>
              );
            })}
          </div>

          {renderRecord && (
            <motion.button
              type="button"
              whileHover={{ y: -1 }}
              whileTap={{ scale: 0.97 }}
              onClick={handleDownload}
              className="flex items-center gap-1.5 rounded-xl border border-white/90 bg-white/70 px-3 py-1.5 text-xs font-semibold text-[#1F2A30] shadow-xs backdrop-blur-md transition hover:bg-white"
            >
              <Download className="h-3.5 w-3.5 text-[#1F5E45]" />
              Export PNG
            </motion.button>
          )}
        </div>
      </div>

      <RenderPipelineBar isRendering={isRendering} activeStage={pipelineStage} />

      {/* Viewport Display */}
      <AnimatePresence mode="wait">
        {!renderRecord ? (
          <motion.div
            key="empty-preview"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.22 }}
            className="relative overflow-hidden rounded-xl border border-[#DCE2DB]/80 bg-[#FAFAF8]/90 shadow-inner"
          >
            {inputSrc ? (
              <div className="relative">
                <img
                  src={inputSrc}
                  alt="Sketch waiting for translation"
                  className="mx-auto block max-h-[580px] w-full object-contain opacity-95"
                />
                {isRendering && (
                  <div className="pointer-events-none absolute inset-0 overflow-hidden bg-[#1F5E45]/[0.04] backdrop-blur-[1px]">
                    <div className="glass-scan-beam h-full w-1/3 bg-gradient-to-r from-transparent via-white/45 to-transparent" />
                  </div>
                )}
              </div>
            ) : (
              <div className="flex aspect-video items-center justify-center text-xs text-[#6B767E]">
                Select or draw a sketch to preview.
              </div>
            )}
          </motion.div>
        ) : viewMode === "split" ? (
          <motion.div
            key={`split-${renderRecord.id}`}
            initial={{ opacity: 0, scale: 0.992 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.992 }}
            transition={{ duration: 0.24, ease: [0.22, 1, 0.36, 1] }}
            ref={sliderBoxRef}
            onPointerDown={(e) => {
              draggingRef.current = true;
              e.currentTarget.setPointerCapture(e.pointerId);
              updateSliderFromPointer(e.clientX);
            }}
            onPointerMove={(e) => {
              if (draggingRef.current) updateSliderFromPointer(e.clientX);
            }}
            onPointerUp={() => {
              draggingRef.current = false;
            }}
            className="relative mx-auto w-fit max-w-full cursor-ew-resize select-none overflow-hidden rounded-xl border border-white/80 bg-[#161B1D] shadow-[0_14px_34px_-12px_rgba(17,24,28,0.28)]"
          >
            <img
              src={outputSrc}
              alt="Photorealistic office render"
              className="pointer-events-none block max-h-[600px] w-auto max-w-full"
            />

            <div
              style={{ clipPath: `inset(0 ${100 - splitPct}% 0 0)` }}
              className="pointer-events-none absolute inset-0"
            >
              <img
                src={inputSrc}
                alt="Input office interior sketch"
                className="h-full w-full object-fill"
              />
            </div>

            {/* Divider line & glass drag handle */}
            <div
              style={{ left: `${splitPct}%` }}
              className="pointer-events-none absolute inset-y-0 -translate-x-1/2"
            >
              <div className="h-full w-0.5 bg-white/95 shadow-[0_0_12px_rgba(0,0,0,0.5)]" />
              <div className="absolute left-1/2 top-1/2 flex h-10 w-10 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full border border-white/85 bg-[#1F5E45]/90 text-white shadow-[0_8px_24px_rgba(17,24,28,0.35)] backdrop-blur-md">
                <MoveHorizontal className="h-4 w-4" />
              </div>
            </div>

            <span className="pointer-events-none absolute bottom-3 left-3 rounded-lg border border-white/75 bg-white/80 px-2.5 py-1 text-[11px] font-semibold text-[#11181C] shadow-sm backdrop-blur-md">
              Input: Office Sketch
            </span>
            <span className="pointer-events-none absolute bottom-3 right-3 rounded-lg border border-white/15 bg-[#11181C]/72 px-2.5 py-1 text-[11px] font-semibold text-white shadow-sm backdrop-blur-md">
              {renderRecord.is_photoreal_ai
                ? "Output: Photoreal Render"
                : "Preview: Offline Structural Shading"}
            </span>
          </motion.div>
        ) : viewMode === "side-by-side" ? (
          <motion.div
            key={`sbs-${renderRecord.id}`}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -4 }}
            transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }}
            className="grid grid-cols-1 gap-3 md:grid-cols-2"
          >
            <div className="overflow-hidden rounded-xl border border-white/85 bg-white/75 shadow-sm backdrop-blur-md">
              <div className="border-b border-[#E7ECE6]/80 px-3 py-1.5 text-[11px] font-semibold text-[#5C666E]">
                Input: Office Interior Sketch
              </div>
              <img src={inputSrc} alt="Input sketch" className="max-h-[460px] w-full object-contain" />
            </div>
            <div className="overflow-hidden rounded-xl border border-white/85 bg-[#161B1D] shadow-sm">
              <div className="border-b border-[#E7ECE6]/80 bg-white/90 px-3 py-1.5 text-[11px] font-semibold text-[#1F5E45] backdrop-blur-md">
                Output: {renderRecord.style_label} ({renderRecord.lighting_label})
              </div>
              <img src={outputSrc} alt="Photoreal render" className="max-h-[460px] w-full object-contain" />
            </div>
          </motion.div>
        ) : (
          <motion.div
            key={`view-${viewMode}-${renderRecord.id}`}
            initial={{ opacity: 0, scale: 0.992 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.992 }}
            transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }}
            className="space-y-3"
          >
            <div
              onClick={handleAnnotateClick}
              className={`relative mx-auto w-fit max-w-full overflow-hidden rounded-xl border border-white/80 bg-[#161B1D] shadow-[0_14px_34px_-12px_rgba(17,24,28,0.28)] ${
                viewMode === "annotate" ? "cursor-crosshair" : ""
              }`}
            >
              <img
                src={outputSrc}
                alt="Photorealistic office render"
                className="block max-h-[600px] w-auto max-w-full"
              />

              {(viewMode === "annotate" || renderRecord.comments.length > 0) &&
                renderRecord.comments.map((pin: PinComment, i: number) => (
                  <motion.div
                    key={pin.id}
                    initial={{ scale: 0.4, opacity: 0 }}
                    animate={{ scale: 1, opacity: 1 }}
                    transition={{ type: "spring", stiffness: 420, damping: 24 }}
                    style={{ left: `${pin.x_pct}%`, top: `${pin.y_pct}%` }}
                    title={`${pin.author}: ${pin.comment}`}
                    className="group absolute -translate-x-1/2 -translate-y-1/2"
                  >
                    <div className="flex h-6 w-6 items-center justify-center rounded-full border-2 border-white bg-[#1F5E45] text-[10px] font-bold text-white shadow-md transition-transform group-hover:scale-115">
                      {i + 1}
                    </div>
                    <div className="pointer-events-none absolute left-7 top-0 z-20 hidden w-56 rounded-xl border border-white/90 bg-white/92 p-2.5 text-left shadow-xl backdrop-blur-xl group-hover:block">
                      <div className="text-[11px] font-bold text-[#11181C]">
                        {pin.author}{" "}
                        <span className="font-normal text-[#6B767E]">· {pin.role}</span>
                      </div>
                      <p className="mt-1 text-[11px] text-[#354047]">{pin.comment}</p>
                    </div>
                  </motion.div>
                ))}

              {pendingPin && (
                <motion.div
                  initial={{ scale: 0.5, opacity: 0 }}
                  animate={{ scale: 1, opacity: 1 }}
                  style={{ left: `${pendingPin.x_pct}%`, top: `${pendingPin.y_pct}%` }}
                  className="absolute -translate-x-1/2 -translate-y-1/2"
                >
                  <div className="flex h-6 w-6 animate-pulse items-center justify-center rounded-full border-2 border-white bg-[#C48B52] text-[10px] font-bold text-white shadow-md">
                    +
                  </div>
                </motion.div>
              )}

              {viewMode === "annotate" && (
                <div className="pointer-events-none absolute left-3 top-3 rounded-lg border border-white/15 bg-[#11181C]/72 px-2.5 py-1 text-[11px] font-medium text-white backdrop-blur-md">
                  Click anywhere on the render to drop a stakeholder review pin
                </div>
              )}
            </div>

            <AnimatePresence>
              {pendingPin && (
                <motion.form
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: 6 }}
                  transition={{ duration: 0.2, ease: [0.22, 1, 0.36, 1] }}
                  onSubmit={submitPin}
                  className="glass-subcard rounded-xl p-3"
                >
                  <div className="mb-2 flex items-center justify-between">
                    <span className="flex items-center gap-1.5 text-xs font-bold text-[#11181C]">
                      <MessageSquarePlus className="h-3.5 w-3.5 text-[#1F5E45]" />
                      Add Stakeholder Pin at ({pendingPin.x_pct}%, {pendingPin.y_pct}%)
                    </span>
                    <button
                      type="button"
                      onClick={() => setPendingPin(null)}
                      className="rounded p-1 text-[#5C666E] hover:bg-white"
                    >
                      <X className="h-3.5 w-3.5" />
                    </button>
                  </div>
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                    <input
                      type="text"
                      value={author}
                      onChange={(e) => setAuthor(e.target.value)}
                      placeholder="Reviewer Name"
                      className="rounded-lg border border-[#DCE2DB] bg-white/90 px-2.5 py-1.5 text-xs outline-none focus:border-[#1F5E45]"
                      required
                    />
                    <input
                      type="text"
                      value={role}
                      onChange={(e) => setRole(e.target.value)}
                      placeholder="Role (e.g., VP Workplace)"
                      className="rounded-lg border border-[#DCE2DB] bg-white/90 px-2.5 py-1.5 text-xs outline-none focus:border-[#1F5E45]"
                    />
                  </div>
                  <div className="mt-2 flex gap-2">
                    <input
                      type="text"
                      value={commentText}
                      onChange={(e) => setCommentText(e.target.value)}
                      placeholder="e.g., Swap pendant lighting to warmer 2700K or widen walkway..."
                      className="flex-1 rounded-lg border border-[#DCE2DB] bg-white/90 px-2.5 py-1.5 text-xs outline-none focus:border-[#1F5E45]"
                      required
                    />
                    <button
                      type="submit"
                      disabled={savingPin}
                      className="rounded-lg bg-[#1F5E45] px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-[#184B37] disabled:opacity-50"
                    >
                      {savingPin ? "Saving..." : "Post Pin"}
                    </button>
                  </div>
                </motion.form>
              )}
            </AnimatePresence>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Telemetry & Quick Stakeholder Action Strip */}
      {renderRecord && (
        <motion.div
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.25 }}
          className="glass-subcard flex flex-wrap items-center justify-between gap-3 rounded-xl px-3.5 py-2.5"
        >
          <div className="flex flex-wrap items-center gap-4 text-xs">
            <div>
              <span className="text-[#6B767E]">Edge Align </span>
              <span className="font-mono font-semibold text-[#11181C]">
                {renderRecord.metrics.edge_preservation}%
              </span>
            </div>
            <div>
              <span className="text-[#6B767E]">Structure </span>
              <span className="font-mono font-semibold text-[#11181C]">
                {renderRecord.metrics.structural_fidelity}%
              </span>
            </div>
            <div>
              <span className="text-[#6B767E]">Engine </span>
              <span className="font-medium text-[#1F5E45]">{renderRecord.engine_mode_label}</span>
            </div>
            <div>
              <span className="text-[#6B767E]">Time </span>
              <span className="font-mono font-semibold text-[#11181C]">
                {(renderRecord.metrics.inference_ms / 1000).toFixed(2)}s
              </span>
            </div>
          </div>

          <div className="flex items-center gap-1.5">
            <motion.button
              type="button"
              whileHover={{ y: -1 }}
              whileTap={{ scale: 0.97 }}
              onClick={() => onUpdateStatus(renderRecord.id, "approved", author)}
              className="flex items-center gap-1 rounded-lg bg-[#1F5E45] px-3 py-1.5 text-[11px] font-semibold text-white shadow-xs transition hover:bg-[#184B37]"
            >
              <CheckCircle2 className="h-3.5 w-3.5" />
              Approve Design
            </motion.button>
          </div>
        </motion.div>
      )}
    </motion.section>
  );
}

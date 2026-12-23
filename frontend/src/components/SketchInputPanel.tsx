import { useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { ImagePlus, PenTool, Sparkles, Upload } from "lucide-react";
import type { SamplePreset } from "../types";
import { InteractiveCanvas } from "./InteractiveCanvas";

type InputMode = "samples" | "upload" | "canvas";

interface SketchInputPanelProps {
  samples: SamplePreset[];
  selectedSampleId: string | null;
  sketchDataUrl: string;
  onSelectSample: (sample: SamplePreset) => void;
  onUpdateSketch: (dataUrl: string, sampleId?: string | null) => void;
}

export function SketchInputPanel({
  samples,
  selectedSampleId,
  sketchDataUrl,
  onSelectSample,
  onUpdateSketch,
}: SketchInputPanelProps) {
  const [mode, setMode] = useState<InputMode>("samples");
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const readFile = (file: File) => {
    if (!file.type.startsWith("image/")) return;
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === "string") {
        onUpdateSketch(reader.result, null);
      }
    };
    reader.readAsDataURL(file);
  };

  const modeTabs = [
    { id: "samples" as const, label: "Presets", icon: Sparkles },
    { id: "upload" as const, label: "Upload", icon: Upload },
    { id: "canvas" as const, label: "Sketch Pad", icon: PenTool },
  ];

  return (
    <motion.section
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.38, delay: 0.04, ease: [0.22, 1, 0.36, 1] }}
      className="glass-panel rounded-2xl p-4"
    >
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="font-display text-sm font-bold text-[#11181C]">
            1. Input: Office Interior Sketch
          </h2>
        </div>

        <div className="glass-pill-bar flex rounded-xl p-1 text-xs font-semibold">
          {modeTabs.map(({ id, label, icon: Icon }) => {
            const active = mode === id;
            return (
              <button
                key={id}
                type="button"
                onClick={() => setMode(id)}
                className={`relative flex items-center gap-1.5 rounded-lg px-2.5 py-1 transition ${
                  active ? "text-[#11181C]" : "text-[#5C666E] hover:text-[#11181C]"
                }`}
              >
                {active && (
                  <motion.span
                    layoutId="input-mode-pill"
                    transition={{ type: "spring", stiffness: 450, damping: 35 }}
                    className="absolute inset-0 rounded-lg border border-white/90 bg-white/95 shadow-xs"
                  />
                )}
                <Icon className="relative z-10 h-3.5 w-3.5 text-[#1F5E45]" />
                <span className="relative z-10">{label}</span>
              </button>
            );
          })}
        </div>
      </div>

      <AnimatePresence mode="wait">
        {mode === "samples" && (
          <motion.div
            key="mode-samples"
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -4 }}
            transition={{ duration: 0.2, ease: [0.22, 1, 0.36, 1] }}
            className="grid grid-cols-1 gap-2.5 sm:grid-cols-2"
          >
            {samples.map((sample, idx) => {
              const active = selectedSampleId === sample.id;
              return (
                <motion.button
                  key={sample.id}
                  type="button"
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.25, delay: idx * 0.04, ease: [0.22, 1, 0.36, 1] }}
                  whileHover={{ y: -2 }}
                  whileTap={{ scale: 0.99 }}
                  onClick={() => onSelectSample(sample)}
                  className={`group overflow-hidden rounded-xl border text-left transition ${
                    active
                      ? "border-[#1F5E45] bg-[#EFF7F3]/90 ring-2 ring-[#1F5E45]/18 shadow-sm"
                      : "border-white/85 bg-white/60 hover:border-[#1F5E45]/45 hover:bg-white/85"
                  }`}
                >
                  <div className="relative aspect-video overflow-hidden bg-[#FAFAF8]">
                    <img
                      src={sample.sketch_data_url}
                      alt={sample.title}
                      className="h-full w-full object-cover transition duration-500 ease-out group-hover:scale-[1.03]"
                    />
                    <span className="absolute left-2 top-2 rounded-md border border-white/80 bg-white/82 px-2 py-0.5 text-[10px] font-semibold text-[#1F2A30] shadow-xs backdrop-blur-md">
                      {sample.category}
                    </span>
                  </div>
                  <div className="p-2.5">
                    <div className="text-xs font-bold text-[#11181C]">{sample.title}</div>
                    <div className="mt-0.5 line-clamp-2 text-[11px] text-[#5C666E]">
                      {sample.description}
                    </div>
                  </div>
                </motion.button>
              );
            })}
          </motion.div>
        )}

        {mode === "upload" && (
          <motion.div
            key="mode-upload"
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -4 }}
            transition={{ duration: 0.2, ease: [0.22, 1, 0.36, 1] }}
            className="space-y-3"
          >
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setIsDragging(true);
              }}
              onDragLeave={() => setIsDragging(false)}
              onDrop={(e) => {
                e.preventDefault();
                setIsDragging(false);
                const file = e.dataTransfer.files?.[0];
                if (file) readFile(file);
              }}
              onClick={() => fileInputRef.current?.click()}
              className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-8 text-center backdrop-blur-sm transition ${
                isDragging
                  ? "border-[#1F5E45] bg-[#EFF7F3]/90"
                  : "border-[#CFD8D0] bg-white/55 hover:border-[#1F5E45]/60 hover:bg-white/80"
              }`}
            >
              <div className="mb-2 flex h-11 w-11 items-center justify-center rounded-full bg-[#E8F2ED] text-[#1F5E45] shadow-xs">
                <ImagePlus className="h-5 w-5" />
              </div>
              <p className="text-xs font-semibold text-[#11181C]">
                Drop an office interior sketch here or click to browse
              </p>
              <p className="mt-1 text-[11px] text-[#5C666E]">
                Supports PNG, JPG, WEBP architectural line drawings or perspective iPad sketches
              </p>
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                className="hidden"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) readFile(file);
                }}
              />
            </div>

            {sketchDataUrl && (
              <div className="overflow-hidden rounded-xl border border-white/85 bg-[#FAFAF8]/90">
                <img
                  src={sketchDataUrl}
                  alt="Uploaded office sketch preview"
                  className="aspect-video w-full object-contain"
                />
              </div>
            )}
          </motion.div>
        )}

        {mode === "canvas" && (
          <motion.div
            key="mode-canvas"
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -4 }}
            transition={{ duration: 0.2, ease: [0.22, 1, 0.36, 1] }}
          >
            <InteractiveCanvas
              seedImageUrl={sketchDataUrl || null}
              onChangeSketch={(url) => onUpdateSketch(url, null)}
            />
          </motion.div>
        )}
      </AnimatePresence>
    </motion.section>
  );
}

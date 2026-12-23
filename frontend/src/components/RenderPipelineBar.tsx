import { AnimatePresence, motion } from "framer-motion";
import { Check, Loader2 } from "lucide-react";

const PIPELINE_STAGES = [
  "Edge & Perspective Extraction",
  "Spatial Depth & Layout Conditioning",
  "Material & Lighting Synthesis",
  "Photoreal Tone Mapping & Metrics",
];

interface RenderPipelineBarProps {
  isRendering: boolean;
  activeStage: number;
}

export function RenderPipelineBar({ isRendering, activeStage }: RenderPipelineBarProps) {
  return (
    <AnimatePresence>
      {isRendering && (
        <motion.div
          initial={{ opacity: 0, y: -8, scale: 0.99 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          exit={{ opacity: 0, y: -6, scale: 0.99 }}
          transition={{ duration: 0.24, ease: [0.22, 1, 0.36, 1] }}
          className="relative overflow-hidden rounded-xl border border-[#C6DDD1]/85 bg-[#EFF7F3]/80 px-4 py-3 backdrop-blur-md"
        >
          <div className="glass-scan-beam pointer-events-none absolute inset-y-0 left-0 w-1/3 bg-gradient-to-r from-transparent via-white/55 to-transparent" />
          <div className="relative mb-2 flex flex-wrap items-center justify-between gap-2 text-xs font-semibold text-[#1F5E45]">
            <span className="flex items-center gap-2">
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
              Synthesizing photorealistic office render (local ControlNet CPU diffusion takes ~1–3 min)...
            </span>
            <span className="font-mono text-[11px]">
              Stage {Math.min(activeStage + 1, PIPELINE_STAGES.length)}/{PIPELINE_STAGES.length}
            </span>
          </div>
          <div className="relative grid grid-cols-2 gap-2 sm:grid-cols-4">
            {PIPELINE_STAGES.map((label, idx) => {
              const done = idx < activeStage;
              const active = idx === activeStage;
              return (
                <motion.div
                  key={label}
                  animate={{
                    scale: active ? 1.01 : 1,
                  }}
                  transition={{ duration: 0.2 }}
                  className={`flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-[11px] font-medium transition ${
                    done
                      ? "bg-[#1F5E45] text-white shadow-xs"
                      : active
                        ? "border border-[#1F5E45]/60 bg-white/90 text-[#1F5E45] shadow-xs"
                        : "bg-white/50 text-[#6B767E]"
                  }`}
                >
                  {done ? (
                    <Check className="h-3 w-3 shrink-0" />
                  ) : (
                    <span
                      className={`h-1.5 w-1.5 shrink-0 rounded-full bg-current ${
                        active ? "animate-pulse" : ""
                      }`}
                    />
                  )}
                  <span className="truncate">{label}</span>
                </motion.div>
              );
            })}
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

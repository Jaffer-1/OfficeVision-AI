import { motion } from "framer-motion";
import { Loader2, Sparkles } from "lucide-react";
import type { EngineChoice, PresetsCatalog } from "../types";
import { ThemedSelect, type SelectOptionItem } from "./ThemedSelect";

const ENGINE_OPTIONS: SelectOptionItem[] = [
  { id: "auto", label: "Auto (Best Photoreal AI)" },
  { id: "controlnet", label: "Local ControlNet Diffusion (Free)" },
  { id: "gemini", label: "Google Gemini Image (Paid Tier)" },
  { id: "replicate", label: "Replicate ControlNet" },
  { id: "huggingface", label: "Hugging Face ControlNet" },
  { id: "openai", label: "OpenAI gpt-image-1" },
  { id: "local", label: "Fast Offline Preview" },
];

interface ControlDockProps {
  presets: PresetsCatalog | null;
  projectName: string;
  onProjectNameChange: (v: string) => void;
  styleId: string;
  onStyleChange: (v: string) => void;
  lightingId: string;
  onLightingChange: (v: string) => void;
  flooring: string;
  onFlooringChange: (v: string) => void;
  partitionType: string;
  onPartitionChange: (v: string) => void;
  structureFidelity: number;
  onFidelityChange: (v: number) => void;
  customNotes: string;
  onCustomNotesChange: (v: string) => void;
  engineChoice: EngineChoice;
  onEngineChoiceChange: (v: EngineChoice) => void;
  isRendering: boolean;
  onRender: () => void;
}

export function ControlDock(props: ControlDockProps) {
  const { presets } = props;

  return (
    <motion.aside
      initial={{ opacity: 0, x: 10 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ duration: 0.38, delay: 0.06, ease: [0.22, 1, 0.36, 1] }}
      className="glass-panel space-y-4 rounded-2xl p-4"
    >
      <div>
        <h2 className="font-display text-sm font-bold text-[#11181C]">
          Design & Material Synthesis
        </h2>
      </div>

      {/* Project Title */}
      <div>
        <label className="mb-1 block text-[11px] font-semibold uppercase tracking-wide text-[#5C666E]">
          Corporate Project Title
        </label>
        <input
          type="text"
          value={props.projectName}
          onChange={(e) => props.onProjectNameChange(e.target.value)}
          placeholder="e.g., Floor 14 Executive Hub"
          className="w-full rounded-xl border border-[#DCE2DB]/85 bg-white/65 px-3 py-2 text-xs font-medium text-[#11181C] outline-none backdrop-blur-sm transition focus:border-[#1F5E45] focus:bg-white/95"
        />
      </div>

      {/* Architectural Style */}
      <div>
        <label className="mb-1.5 block text-[11px] font-semibold uppercase tracking-wide text-[#5C666E]">
          Architectural Style
        </label>
        <div className="space-y-1.5">
          {presets?.styles.map((style) => {
            const active = props.styleId === style.id;
            return (
              <motion.button
                key={style.id}
                type="button"
                whileHover={{ x: 2 }}
                whileTap={{ scale: 0.99 }}
                transition={{ duration: 0.14 }}
                onClick={() => props.onStyleChange(style.id)}
                className={`flex w-full items-center justify-between gap-2 rounded-xl border px-3 py-2 text-left transition ${
                  active
                    ? "border-[#1F5E45] bg-[#EFF7F3]/90 ring-1 ring-[#1F5E45]/20 shadow-xs"
                    : "border-white/85 bg-white/55 hover:border-[#1F5E45]/40 hover:bg-white/85"
                }`}
              >
                <div className="min-w-0">
                  <div className="text-xs font-semibold text-[#11181C]">{style.label}</div>
                  <div className="truncate text-[11px] text-[#5C666E]">{style.subtitle}</div>
                </div>
                <div className="flex shrink-0 -space-x-1">
                  {style.palette.map((hex) => (
                    <span
                      key={hex}
                      style={{ backgroundColor: hex }}
                      className="h-4 w-4 rounded-full border border-white shadow-xs"
                    />
                  ))}
                </div>
              </motion.button>
            );
          })}
        </div>
      </div>

      {/* Lighting Atmosphere */}
      <div>
        <label className="mb-1.5 block text-[11px] font-semibold uppercase tracking-wide text-[#5C666E]">
          Lighting Atmosphere
        </label>
        <div className="grid grid-cols-2 gap-1.5">
          {presets?.lighting.map((item) => {
            const active = props.lightingId === item.id;
            return (
              <motion.button
                key={item.id}
                type="button"
                whileHover={{ y: -1 }}
                whileTap={{ scale: 0.985 }}
                transition={{ duration: 0.14 }}
                onClick={() => props.onLightingChange(item.id)}
                className={`rounded-xl border p-2 text-left transition ${
                  active
                    ? "border-[#1F5E45] bg-[#EFF7F3]/90 ring-1 ring-[#1F5E45]/15 shadow-xs"
                    : "border-white/85 bg-white/55 hover:border-[#1F5E45]/40 hover:bg-white/85"
                }`}
              >
                <div className="mb-1 flex gap-1">
                  {item.palette.map((hex) => (
                    <span
                      key={hex}
                      style={{ backgroundColor: hex }}
                      className="h-2.5 w-4 rounded-sm shadow-[inset_0_0_0_1px_rgba(0,0,0,0.06)]"
                    />
                  ))}
                </div>
                <div className="text-[11px] font-semibold text-[#11181C]">{item.label}</div>
              </motion.button>
            );
          })}
        </div>
      </div>

      {/* Flooring & Partitions */}
      <div className="grid grid-cols-2 gap-2">
        <ThemedSelect
          label="Flooring"
          value={props.flooring}
          options={presets?.flooring ?? []}
          onChange={props.onFlooringChange}
        />
        <ThemedSelect
          label="Partitions"
          value={props.partitionType}
          options={presets?.partitions ?? []}
          onChange={props.onPartitionChange}
          alignRight
        />
      </div>

      {/* Sketch Structure Lock */}
      <div className="glass-subcard rounded-xl p-3">
        <div className="mb-1 flex justify-between text-xs">
          <span className="font-medium text-[#354047]">Sketch Structure Lock</span>
          <span className="font-mono font-semibold text-[#1F5E45]">
            {Math.round(props.structureFidelity * 100)}%
          </span>
        </div>
        <input
          type="range"
          min={0.35}
          max={1.0}
          step={0.05}
          value={props.structureFidelity}
          onChange={(e) => props.onFidelityChange(Number(e.target.value))}
          className="studio-slider w-full"
        />
      </div>

      {/* Design Notes */}
      <div>
        <label className="mb-1 block text-[11px] font-semibold uppercase tracking-wide text-[#5C666E]">
          Design Notes
        </label>
        <textarea
          rows={2}
          value={props.customNotes}
          onChange={(e) => props.onCustomNotesChange(e.target.value)}
          placeholder="e.g., Add acoustic felt ceiling baffles and warm cognac leather lounge chairs..."
          className="w-full resize-none rounded-xl border border-[#DCE2DB]/85 bg-white/65 px-3 py-2 text-xs text-[#11181C] outline-none backdrop-blur-sm transition focus:border-[#1F5E45] focus:bg-white/95"
        />
      </div>

      {/* Engine Override */}
      <div className="flex items-center justify-between gap-3 text-xs">
        <span className="shrink-0 font-medium text-[#5C666E]">Translation Engine</span>
        <div className="min-w-[185px] flex-1">
          <ThemedSelect
            value={props.engineChoice}
            options={ENGINE_OPTIONS}
            onChange={(v) => props.onEngineChoiceChange(v as EngineChoice)}
            alignRight
            openDirection="auto"
          />
        </div>
      </div>

      <motion.button
        type="button"
        disabled={props.isRendering}
        whileHover={props.isRendering ? undefined : { y: -1 }}
        whileTap={props.isRendering ? undefined : { scale: 0.985 }}
        onClick={props.onRender}
        className="group relative flex w-full items-center justify-center gap-2 overflow-hidden rounded-xl bg-gradient-to-r from-[#1F5E45] to-[#184B37] px-4 py-3 text-sm font-bold text-white shadow-[0_10px_24px_-6px_rgba(31,94,69,0.45),inset_0_1px_0_rgba(255,255,255,0.22)] transition hover:shadow-[0_14px_28px_-6px_rgba(31,94,69,0.55)] disabled:cursor-not-allowed disabled:opacity-60"
      >
        <span className="pointer-events-none absolute inset-y-0 -left-full w-1/2 skew-x-[-20deg] bg-gradient-to-r from-transparent via-white/25 to-transparent transition-transform duration-700 group-hover:translate-x-[320%]" />
        {props.isRendering ? (
          <>
            <Loader2 className="relative h-4 w-4 animate-spin" />
            <span className="relative">Synthesizing Photoreal Render...</span>
          </>
        ) : (
          <>
            <Sparkles className="relative h-4 w-4" />
            <span className="relative">Generate Photoreal Render</span>
          </>
        )}
      </motion.button>
    </motion.aside>
  );
}

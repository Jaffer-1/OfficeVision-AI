import { useEffect, useState } from "react";
import { AnimatePresence, MotionConfig, motion } from "framer-motion";
import { AlertCircle, History } from "lucide-react";
import { ApprovalBoard } from "./components/ApprovalBoard";
import { ComparisonViewport, type ViewportMode } from "./components/ComparisonViewport";
import { ControlDock } from "./components/ControlDock";
import { EngineSettingsModal } from "./components/EngineSettingsModal";
import { Header } from "./components/Header";
import { SketchInputPanel } from "./components/SketchInputPanel";
import { api } from "./services/api";
import type {
  ApprovalStatus,
  EngineChoice,
  EngineSettingsUpdate,
  EngineStatusResponse,
  PresetsCatalog,
  RenderRecord,
  SamplePreset,
} from "./types";

export default function App() {
  const [activeTab, setActiveTab] = useState<"studio" | "approvals">("studio");
  const [viewportMode, setViewportMode] = useState<ViewportMode>("split");
  const [presets, setPresets] = useState<PresetsCatalog | null>(null);
  const [samples, setSamples] = useState<SamplePreset[]>([]);
  const [engineStatus, setEngineStatus] = useState<EngineStatusResponse | null>(null);
  const [renders, setRenders] = useState<RenderRecord[]>([]);

  const [selectedSampleId, setSelectedSampleId] = useState<string | null>(null);
  const [sketchDataUrl, setSketchDataUrl] = useState<string>("");
  const [activeRender, setActiveRender] = useState<RenderRecord | null>(null);

  const [projectName, setProjectName] = useState("HQ Workplace Concept");
  const [styleId, setStyleId] = useState("modern-oak-glass");
  const [lightingId, setLightingId] = useState("golden-hour");
  const [flooring, setFlooring] = useState("warm-oak");
  const [partitionType, setPartitionType] = useState("black-steel-glass");
  const [structureFidelity, setStructureFidelity] = useState(0.85);
  const [customNotes, setCustomNotes] = useState("");
  const [engineChoice, setEngineChoice] = useState<EngineChoice>("auto");

  const [isRendering, setIsRendering] = useState(false);
  const [pipelineStage, setPipelineStage] = useState(0);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [settingsOpen, setSettingsOpen] = useState(false);

  useEffect(() => {
    let mounted = true;
    async function bootstrap() {
      try {
        const [presetsData, samplesData, engineData, historyData] = await Promise.all([
          api.getPresets(),
          api.getSamples(),
          api.getEngineStatus(),
          api.listRenders(),
        ]);
        if (!mounted) return;
        setPresets(presetsData);
        setSamples(samplesData);
        setEngineStatus(engineData);
        setRenders(historyData);

        if (samplesData.length > 0) {
          const first = samplesData[0];
          setSelectedSampleId(first.id);
          setSketchDataUrl(first.sketch_data_url);
          setProjectName(first.title);
          setStyleId(first.recommended_style);
          setLightingId(first.recommended_lighting);
        }
        if (historyData.length > 0) {
          setActiveRender(historyData[0]);
        }
      } catch (err) {
        if (!mounted) return;
        setErrorMsg(
          err instanceof Error ? err.message : "Unable to connect to OfficeVision AI backend."
        );
      }
    }
    bootstrap();
    return () => {
      mounted = false;
    };
  }, []);

  const handleSelectSample = (sample: SamplePreset) => {
    setSelectedSampleId(sample.id);
    setSketchDataUrl(sample.sketch_data_url);
    setProjectName(sample.title);
    setStyleId(sample.recommended_style);
    setLightingId(sample.recommended_lighting);
    setActiveRender(null);
    setErrorMsg(null);
  };

  const handleUpdateSketch = (dataUrl: string, sampleId: string | null = null) => {
    setSelectedSampleId(sampleId);
    setSketchDataUrl(dataUrl);
    setActiveRender(null);
    setErrorMsg(null);
  };

  const handleRender = async () => {
    if (!sketchDataUrl) {
      setErrorMsg("Please select, upload, or draw an office interior sketch first.");
      return;
    }
    setErrorMsg(null);
    setIsRendering(true);
    setPipelineStage(0);

    const timer = window.setInterval(() => {
      setPipelineStage((prev) => (prev < 3 ? prev + 1 : prev));
    }, 350);

    try {
      const created = await api.renderSketch({
        sketch_base64: sketchDataUrl,
        sample_id: selectedSampleId,
        style_id: styleId,
        lighting_id: lightingId,
        flooring,
        partition_type: partitionType,
        greenery_level: "medium",
        structure_fidelity: structureFidelity,
        photorealism: 8,
        seed: 42,
        custom_notes: customNotes,
        project_name: projectName,
        engine: engineChoice,
      });
      setPipelineStage(3);
      setViewportMode("split");
      setActiveRender(created);
      setRenders((prev) => [created, ...prev.filter((r) => r.id !== created.id)]);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to render office sketch.");
    } finally {
      window.clearInterval(timer);
      setIsRendering(false);
    }
  };

  const handleAddPinComment = async (
    renderId: string,
    payload: { x_pct: number; y_pct: number; author: string; role: string; comment: string }
  ) => {
    const newComment = await api.addComment(renderId, payload);
    const applyUpdate = (rec: RenderRecord): RenderRecord =>
      rec.id === renderId
        ? {
            ...rec,
            status: "changes_requested",
            reviewer: newComment.author,
            comments: [...rec.comments, newComment],
          }
        : rec;
    setRenders((prev) => prev.map(applyUpdate));
    setActiveRender((prev) => (prev ? applyUpdate(prev) : prev));
  };

  const handleUpdateStatus = async (
    renderId: string,
    status: ApprovalStatus,
    reviewer: string
  ) => {
    const updated = await api.updateStatus(renderId, status, reviewer);
    setRenders((prev) =>
      prev.map((r) =>
        r.id === renderId
          ? { ...updated, sketch_data_url: r.sketch_data_url, render_data_url: r.render_data_url }
          : r
      )
    );
    setActiveRender((prev) =>
      prev && prev.id === renderId
        ? { ...updated, sketch_data_url: prev.sketch_data_url, render_data_url: prev.render_data_url }
        : prev
    );
  };

  const handleDeleteRender = async (renderId: string) => {
    await api.deleteRender(renderId);
    setRenders((prev) => prev.filter((r) => r.id !== renderId));
    if (activeRender?.id === renderId) {
      setActiveRender(null);
    }
  };

  const handleSaveEngineSettings = async (payload: EngineSettingsUpdate) => {
    const updated = await api.updateEngineSettings(payload);
    setEngineStatus(updated);
  };

  return (
    <MotionConfig reducedMotion="user">
      <div className="studio-grid-bg min-h-screen">
        <Header
          activeTab={activeTab}
          onTabChange={setActiveTab}
          approvalCount={renders.length}
          engineStatus={engineStatus}
          onOpenEngineSettings={() => setSettingsOpen(true)}
        />

        <main className="mx-auto max-w-[1480px] px-4 py-5 sm:px-6">
          <AnimatePresence>
            {engineStatus && !engineStatus.photoreal_ai_ready && (
              <motion.div
                initial={{ opacity: 0, y: -6 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -6 }}
                className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-200/85 bg-amber-50/85 px-4 py-2.5 text-xs text-amber-950 backdrop-blur-md"
              >
                <div>
                  <span className="font-bold">Offline Structural Shading Mode:</span> No generative AI
                  API key is connected yet, so renders currently apply lightweight color &amp; depth
                  shading over your sketch. Connect a free{" "}
                  <span className="font-semibold">Google Gemini API key</span> (or Replicate / OpenAI /
                  Hugging Face token) for true architectural photorealism.
                </div>
                <button
                  type="button"
                  onClick={() => setSettingsOpen(true)}
                  className="shrink-0 rounded-lg bg-[#1F5E45] px-3 py-1.5 text-xs font-bold text-white hover:bg-[#184B37]"
                >
                  Connect Photoreal AI Key
                </button>
              </motion.div>
            )}
          </AnimatePresence>

          <AnimatePresence>
            {errorMsg && (
              <motion.div
                initial={{ opacity: 0, y: -6 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -6 }}
                className="mb-4 flex items-center justify-between gap-3 rounded-xl border border-rose-200/85 bg-rose-50/85 px-4 py-2.5 text-xs font-medium text-rose-800 backdrop-blur-md"
              >
                <span className="flex items-center gap-2">
                  <AlertCircle className="h-4 w-4 shrink-0" />
                  {errorMsg}
                </span>
                <button
                  type="button"
                  onClick={() => setErrorMsg(null)}
                  className="font-semibold underline"
                >
                  Dismiss
                </button>
              </motion.div>
            )}
          </AnimatePresence>

          <AnimatePresence mode="wait">
            {activeTab === "studio" ? (
              <motion.div
                key="tab-studio"
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -6 }}
                transition={{ duration: 0.24, ease: [0.22, 1, 0.36, 1] }}
                className="grid grid-cols-1 gap-5 lg:grid-cols-12"
              >
                {/* Left / Center Primary Canvas & Comparison */}
                <div className="space-y-5 lg:col-span-8">
                  <ComparisonViewport
                    sketchUrl={sketchDataUrl}
                    renderRecord={activeRender}
                    isRendering={isRendering}
                    pipelineStage={pipelineStage}
                    viewMode={viewportMode}
                    onViewModeChange={setViewportMode}
                    onAddPinComment={handleAddPinComment}
                    onUpdateStatus={handleUpdateStatus}
                  />

                  <SketchInputPanel
                    samples={samples}
                    selectedSampleId={selectedSampleId}
                    sketchDataUrl={sketchDataUrl}
                    onSelectSample={handleSelectSample}
                    onUpdateSketch={handleUpdateSketch}
                  />

                  {renders.length > 0 && (
                    <section className="glass-panel rounded-2xl p-4">
                      <div className="mb-2.5 flex items-center justify-between">
                        <h3 className="flex items-center gap-2 font-display text-xs font-bold uppercase tracking-wide text-[#5C666E]">
                          <History className="h-3.5 w-3.5 text-[#1F5E45]" />
                          Recent Render Versions
                        </h3>
                        <button
                          type="button"
                          onClick={() => setActiveTab("approvals")}
                          className="text-xs font-semibold text-[#1F5E45] hover:underline"
                        >
                          Open Approval Board →
                        </button>
                      </div>
                      <div className="flex gap-2.5 overflow-x-auto pb-1">
                        {renders.slice(0, 8).map((rec) => (
                          <motion.button
                            key={rec.id}
                            type="button"
                            whileHover={{ y: -2 }}
                            whileTap={{ scale: 0.985 }}
                            onClick={() => {
                              setActiveRender(rec);
                              setSketchDataUrl(rec.sketch_data_url ?? rec.sketch_url);
                            }}
                            className={`w-44 shrink-0 overflow-hidden rounded-xl border text-left transition ${
                              activeRender?.id === rec.id
                                ? "border-[#1F5E45] bg-white/90 ring-2 ring-[#1F5E45]/18"
                                : "border-white/85 bg-white/60 hover:border-[#1F5E45]/40 hover:bg-white/85"
                            }`}
                          >
                            <img
                              src={rec.render_data_url ?? rec.render_url}
                              alt={rec.project_name}
                              className="aspect-video w-full object-cover"
                            />
                            <div className="p-2">
                              <div className="truncate text-[11px] font-bold text-[#11181C]">
                                {rec.project_name}
                              </div>
                              <div className="truncate text-[10px] text-[#5C666E]">
                                {rec.style_label}
                              </div>
                            </div>
                          </motion.button>
                        ))}
                      </div>
                    </section>
                  )}
                </div>

                {/* Right Control Dock */}
                <div className="lg:col-span-4">
                  <div className="lg:sticky lg:top-20">
                    <ControlDock
                      presets={presets}
                      projectName={projectName}
                      onProjectNameChange={setProjectName}
                      styleId={styleId}
                      onStyleChange={setStyleId}
                      lightingId={lightingId}
                      onLightingChange={setLightingId}
                      flooring={flooring}
                      onFlooringChange={setFlooring}
                      partitionType={partitionType}
                      onPartitionChange={setPartitionType}
                      structureFidelity={structureFidelity}
                      onFidelityChange={setStructureFidelity}
                      customNotes={customNotes}
                      onCustomNotesChange={setCustomNotes}
                      engineChoice={engineChoice}
                      onEngineChoiceChange={setEngineChoice}
                      isRendering={isRendering}
                      onRender={handleRender}
                    />
                  </div>
                </div>
              </motion.div>
            ) : (
              <motion.div
                key="tab-approvals"
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -6 }}
                transition={{ duration: 0.24, ease: [0.22, 1, 0.36, 1] }}
              >
                <ApprovalBoard
                  renders={renders}
                  onOpenInStudio={(rec) => {
                    setActiveRender(rec);
                    setSketchDataUrl(rec.sketch_data_url ?? rec.sketch_url);
                    setViewportMode("annotate");
                    setActiveTab("studio");
                  }}
                  onUpdateStatus={handleUpdateStatus}
                  onDelete={handleDeleteRender}
                />
              </motion.div>
            )}
          </AnimatePresence>
        </main>

        <EngineSettingsModal
          open={settingsOpen}
          status={engineStatus}
          onClose={() => setSettingsOpen(false)}
          onSave={handleSaveEngineSettings}
        />
      </div>
    </MotionConfig>
  );
}

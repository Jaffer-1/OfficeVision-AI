import { motion } from "framer-motion";
import { Building2, CheckSquare, Cpu, Layers, Sparkles } from "lucide-react";
import type { EngineStatusResponse } from "../types";

interface HeaderProps {
  activeTab: "studio" | "approvals";
  onTabChange: (tab: "studio" | "approvals") => void;
  approvalCount: number;
  engineStatus: EngineStatusResponse | null;
  onOpenEngineSettings: () => void;
}

export function Header({
  activeTab,
  onTabChange,
  approvalCount,
  engineStatus,
  onOpenEngineSettings,
}: HeaderProps) {
  const photorealReady = Boolean(engineStatus?.photoreal_ai_ready);

  const navTabs = [
    { id: "studio" as const, label: "Render Studio", icon: Layers, count: 0 },
    { id: "approvals" as const, label: "Stakeholder Approvals", icon: CheckSquare, count: approvalCount },
  ];

  return (
    <header className="sticky top-0 z-30 border-b border-white/75 bg-white/70 shadow-[0_6px_28px_-10px_rgba(17,24,28,0.06)] backdrop-blur-xl">
      <div className="mx-auto flex max-w-[1480px] flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <div className="flex items-center gap-3">
          <motion.div
            whileHover={{ scale: 1.04, rotate: -2 }}
            transition={{ type: "spring", stiffness: 420, damping: 24 }}
            className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-[#246D50] to-[#174A35] text-white shadow-[0_6px_16px_-4px_rgba(31,94,69,0.45),inset_0_1px_0_rgba(255,255,255,0.25)]"
          >
            <Building2 className="h-5 w-5" />
          </motion.div>
          <span className="font-display text-lg font-bold tracking-tight text-[#11181C]">
            OfficeVision AI
          </span>
        </div>

        <nav className="glass-pill-bar flex items-center gap-1 rounded-xl p-1">
          {navTabs.map(({ id, label, icon: Icon, count }) => {
            const active = activeTab === id;
            return (
              <button
                key={id}
                type="button"
                onClick={() => onTabChange(id)}
                className={`relative flex items-center gap-2 rounded-lg px-3.5 py-1.5 text-xs font-semibold transition-colors ${
                  active ? "text-[#11181C]" : "text-[#5C666E] hover:text-[#11181C]"
                }`}
              >
                {active && (
                  <motion.span
                    layoutId="header-nav-pill"
                    transition={{ type: "spring", stiffness: 440, damping: 34 }}
                    className="absolute inset-0 rounded-lg border border-white/90 bg-white/90 shadow-[0_2px_8px_-2px_rgba(17,24,28,0.08)]"
                  />
                )}
                <Icon className="relative z-10 h-3.5 w-3.5 text-[#1F5E45]" />
                <span className="relative z-10">{label}</span>
                {count > 0 && (
                  <span className="relative z-10 rounded-full bg-[#1F5E45] px-1.5 py-0.2 text-[10px] font-bold text-white shadow-xs">
                    {count}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="flex items-center gap-2.5">
          <motion.button
            type="button"
            whileHover={{ y: -1 }}
            whileTap={{ scale: 0.985 }}
            transition={{ duration: 0.16, ease: [0.22, 1, 0.36, 1] }}
            onClick={onOpenEngineSettings}
            className={`flex items-center gap-2 rounded-xl border px-3 py-1.5 text-xs font-medium backdrop-blur-md transition ${
              photorealReady
                ? "border-[#C6DDD1]/85 bg-[#EFF7F3]/80 text-[#184B37] shadow-[0_2px_10px_-4px_rgba(31,94,69,0.2)] hover:bg-[#EFF7F3]"
                : "border-amber-200/85 bg-amber-50/80 text-amber-900 hover:bg-amber-50"
            }`}
          >
            {photorealReady ? (
              <span className="relative flex h-2 w-2">
                <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-[#1F5E45] opacity-45" />
                <span className="relative inline-flex h-2 w-2 rounded-full bg-[#1F5E45]" />
              </span>
            ) : (
              <Cpu className="h-3.5 w-3.5 text-amber-700" />
            )}
            {photorealReady && <Sparkles className="h-3.5 w-3.5 text-[#1F5E45]" />}
            <span className="max-w-[220px] truncate">
              {engineStatus?.active_engine_description ?? "Connecting Engine..."}
            </span>
            <span
              className={`rounded-md px-1.5 py-0.5 text-[10px] font-semibold ${
                photorealReady
                  ? "bg-[#1F5E45] text-white"
                  : "bg-amber-200/80 text-amber-950"
              }`}
            >
              {photorealReady ? "AI Connected" : "Connect AI"}
            </span>
          </motion.button>
        </div>
      </div>
    </header>
  );
}

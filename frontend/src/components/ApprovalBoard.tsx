import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  CheckCircle2,
  Clock,
  Eye,
  MessageSquare,
  Trash2,
} from "lucide-react";
import type { ApprovalStatus, RenderRecord } from "../types";

interface ApprovalBoardProps {
  renders: RenderRecord[];
  onOpenInStudio: (record: RenderRecord) => void;
  onUpdateStatus: (renderId: string, status: ApprovalStatus, reviewer: string) => Promise<void>;
  onDelete: (renderId: string) => Promise<void>;
}

const FILTER_TABS: { id: "all" | ApprovalStatus; label: string }[] = [
  { id: "all", label: "All Concepts" },
  { id: "in_review", label: "In Review" },
  { id: "approved", label: "Approved" },
  { id: "changes_requested", label: "Changes Requested" },
];

export function ApprovalBoard({
  renders,
  onOpenInStudio,
  onUpdateStatus,
  onDelete,
}: ApprovalBoardProps) {
  const [filter, setFilter] = useState<"all" | ApprovalStatus>("all");

  const filtered = renders.filter((r) => filter === "all" || r.status === filter);

  return (
    <div className="space-y-5">
      <div className="glass-panel flex flex-wrap items-center justify-between gap-3 rounded-2xl p-4">
        <div>
          <h2 className="font-display text-base font-bold text-[#11181C]">
            Corporate Stakeholder Approval Board
          </h2>
        </div>

        <div className="glass-pill-bar flex flex-wrap gap-1 rounded-xl p-1 text-xs font-semibold">
          {FILTER_TABS.map((tab) => {
            const active = filter === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => setFilter(tab.id)}
                className={`relative rounded-lg px-3 py-1.5 transition ${
                  active ? "text-[#11181C]" : "text-[#5C666E] hover:text-[#11181C]"
                }`}
              >
                {active && (
                  <motion.span
                    layoutId="approval-filter-pill"
                    transition={{ type: "spring", stiffness: 450, damping: 35 }}
                    className="absolute inset-0 rounded-lg border border-white/90 bg-white/95 shadow-xs"
                  />
                )}
                <span className="relative z-10">{tab.label}</span>
              </button>
            );
          })}
        </div>
      </div>

      {filtered.length === 0 ? (
        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          className="glass-panel rounded-2xl border-dashed border-[#CFD8D0] p-12 text-center"
        >
          <p className="text-sm font-semibold text-[#11181C]">
            No rendered office concepts in this view yet.
          </p>
          <p className="mt-1 text-xs text-[#5C666E]">
            Generate a photorealistic render in the Render Studio to submit it for stakeholder approval.
          </p>
        </motion.div>
      ) : (
        <motion.div layout className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          <AnimatePresence>
            {filtered.map((item, idx) => (
              <motion.article
                key={item.id}
                layout
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, scale: 0.96 }}
                transition={{ duration: 0.28, delay: idx * 0.04, ease: [0.22, 1, 0.36, 1] }}
                whileHover={{ y: -3 }}
                className="glass-panel group flex flex-col overflow-hidden rounded-2xl transition-shadow hover:shadow-[0_18px_40px_-12px_rgba(17,24,28,0.14)]"
              >
                <div className="relative aspect-video overflow-hidden bg-[#161B1D]">
                  <img
                    src={item.render_data_url ?? item.render_url}
                    alt={item.project_name}
                    className="h-full w-full object-cover transition duration-500 ease-out group-hover:scale-[1.03]"
                  />
                  <img
                    src={item.sketch_data_url ?? item.sketch_url}
                    alt="Source sketch"
                    className="absolute bottom-2.5 left-2.5 h-14 w-24 rounded-lg border-2 border-white/90 object-cover shadow-md"
                  />
                  <span
                    className={`absolute right-2.5 top-2.5 rounded-full border px-2.5 py-0.5 text-[11px] font-bold shadow-sm backdrop-blur-md ${
                      item.status === "approved"
                        ? "border-emerald-400/50 bg-emerald-600/90 text-white"
                        : item.status === "changes_requested"
                          ? "border-rose-400/50 bg-rose-600/90 text-white"
                          : "border-amber-300/60 bg-amber-300/90 text-[#11181C]"
                    }`}
                  >
                    {item.status === "approved"
                      ? "Approved"
                      : item.status === "changes_requested"
                        ? "Revisions Requested"
                        : "In Review"}
                  </span>
                </div>

                <div className="flex flex-1 flex-col justify-between p-4">
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <h3 className="font-display text-sm font-bold text-[#11181C]">
                        {item.project_name}
                      </h3>
                      <span className="font-mono text-[11px] text-[#6B767E]">
                        {item.metrics.edge_preservation}% align
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-[#5C666E]">
                      {item.style_label} · {item.lighting_label}
                    </p>
                    <div className="mt-2 flex items-center gap-3 text-[11px] text-[#6B767E]">
                      <span className="flex items-center gap-1">
                        <MessageSquare className="h-3.5 w-3.5 text-[#1F5E45]" />
                        {item.comments.length} pin notes
                      </span>
                      <span className="flex items-center gap-1">
                        <Clock className="h-3.5 w-3.5" />
                        {new Date(item.created_at).toLocaleDateString()}
                      </span>
                    </div>
                  </div>

                  <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-[#DCE2DB]/65 pt-3">
                    <motion.button
                      type="button"
                      whileHover={{ y: -1 }}
                      whileTap={{ scale: 0.97 }}
                      onClick={() => onOpenInStudio(item)}
                      className="flex items-center gap-1.5 rounded-lg bg-[#EFF7F3]/95 px-3 py-1.5 text-xs font-semibold text-[#1F5E45] transition hover:bg-[#E0EFE7]"
                    >
                      <Eye className="h-3.5 w-3.5" />
                      Inspect & Pin
                    </motion.button>

                    <div className="flex items-center gap-1">
                      <motion.button
                        type="button"
                        whileHover={{ scale: 1.1 }}
                        whileTap={{ scale: 0.92 }}
                        title="Approve"
                        onClick={() => onUpdateStatus(item.id, "approved", "Executive Sponsor")}
                        className="rounded-lg p-1.5 text-emerald-700 hover:bg-emerald-50/90"
                      >
                        <CheckCircle2 className="h-4 w-4" />
                      </motion.button>
                      <motion.button
                        type="button"
                        whileHover={{ scale: 1.1 }}
                        whileTap={{ scale: 0.92 }}
                        title="Delete render"
                        onClick={() => onDelete(item.id)}
                        className="rounded-lg p-1.5 text-rose-600 hover:bg-rose-50/90"
                      >
                        <Trash2 className="h-4 w-4" />
                      </motion.button>
                    </div>
                  </div>
                </div>
              </motion.article>
            ))}
          </AnimatePresence>
        </motion.div>
      )}
    </div>
  );
}

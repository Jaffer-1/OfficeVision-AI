import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Check, ChevronDown } from "lucide-react";

export interface SelectOptionItem {
  id: string;
  label: string;
  subtitle?: string;
  palette?: string[];
}

interface ThemedSelectProps {
  label?: string;
  value: string;
  options: SelectOptionItem[];
  onChange: (value: string) => void;
  alignRight?: boolean;
  openDirection?: "auto" | "up" | "down";
}

export function ThemedSelect({
  label,
  value,
  options,
  onChange,
  alignRight = false,
  openDirection = "auto",
}: ThemedSelectProps) {
  const [open, setOpen] = useState(false);
  const [dropUp, setDropUp] = useState(false);
  const rootRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!open) return;
    const handleOutside = (e: MouseEvent) => {
      if (rootRef.current && !rootRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    const handleEsc = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", handleOutside);
    document.addEventListener("keydown", handleEsc);
    return () => {
      document.removeEventListener("mousedown", handleOutside);
      document.removeEventListener("keydown", handleEsc);
    };
  }, [open]);

  const toggleOpen = () => {
    if (!open && rootRef.current) {
      if (openDirection === "up") {
        setDropUp(true);
      } else if (openDirection === "down") {
        setDropUp(false);
      } else {
        const rect = rootRef.current.getBoundingClientRect();
        const spaceBelow = window.innerHeight - rect.bottom;
        const spaceAbove = rect.top;
        setDropUp(spaceBelow < 240 && spaceAbove > spaceBelow);
      }
    }
    setOpen((o) => !o);
  };

  const selected = options.find((o) => o.id === value) ?? options[0];

  return (
    <div ref={rootRef} className="relative">
      {label && (
        <label className="mb-1 block text-[11px] font-semibold uppercase tracking-wide text-[#5C666E]">
          {label}
        </label>
      )}
      <button
        type="button"
        aria-haspopup="listbox"
        aria-expanded={open}
        onClick={toggleOpen}
        className={`flex w-full items-center justify-between gap-2 rounded-xl border px-2.5 py-2 text-left text-xs font-medium backdrop-blur-md transition ${
          open
            ? "border-[#1F5E45] bg-white/95 ring-2 ring-[#1F5E45]/15"
            : "border-[#DCE2DB]/85 bg-white/60 hover:border-[#1F5E45]/45 hover:bg-white/85"
        }`}
      >
        <div className="flex min-w-0 items-center gap-2">
          {selected?.palette && selected.palette.length > 0 && (
            <span className="flex shrink-0 -space-x-1">
              {selected.palette.map((hex) => (
                <span
                  key={hex}
                  style={{ backgroundColor: hex }}
                  className="h-3.5 w-3.5 rounded-full border border-white shadow-xs"
                />
              ))}
            </span>
          )}
          <span className="truncate text-[#11181C]">{selected?.label ?? value}</span>
        </div>
        <ChevronDown
          className={`h-3.5 w-3.5 shrink-0 text-[#5C666E] transition-transform duration-200 ${
            open ? "rotate-180 text-[#1F5E45]" : ""
          }`}
        />
      </button>

      <AnimatePresence>
        {open && (
          <motion.div
            role="listbox"
            initial={{ opacity: 0, y: dropUp ? 6 : -6, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: dropUp ? 4 : -4, scale: 0.98 }}
            transition={{ duration: 0.16, ease: [0.22, 1, 0.36, 1] }}
            className={`absolute z-40 max-h-60 w-full min-w-[215px] overflow-y-auto rounded-xl border border-white/90 bg-white/88 p-1 shadow-[0_18px_42px_-10px_rgba(17,24,28,0.18)] ring-1 ring-[#11181C]/[0.05] backdrop-blur-2xl ${
              dropUp ? "bottom-full mb-1.5" : "top-full mt-1.5"
            } ${alignRight ? "right-0" : "left-0"}`}
          >
            {options.map((opt) => {
              const active = opt.id === value;
              return (
                <button
                  key={opt.id}
                  type="button"
                  role="option"
                  aria-selected={active}
                  onClick={() => {
                    onChange(opt.id);
                    setOpen(false);
                  }}
                  className={`flex w-full items-center justify-between gap-2 rounded-lg px-2.5 py-2 text-left transition ${
                    active
                      ? "bg-[#EFF7F3]/95 text-[#1F5E45]"
                      : "text-[#11181C] hover:bg-[#F3F6F2]/85"
                  }`}
                >
                  <div className="flex min-w-0 items-center gap-2">
                    {opt.palette && opt.palette.length > 0 && (
                      <span className="flex shrink-0 -space-x-1">
                        {opt.palette.map((hex) => (
                          <span
                            key={hex}
                            style={{ backgroundColor: hex }}
                            className="h-3.5 w-3.5 rounded-full border border-white shadow-xs"
                          />
                        ))}
                      </span>
                    )}
                    <div className="min-w-0">
                      <div className="truncate text-xs font-semibold">{opt.label}</div>
                      {opt.subtitle && (
                        <div className="truncate text-[10px] text-[#5C666E]">{opt.subtitle}</div>
                      )}
                    </div>
                  </div>
                  {active && <Check className="h-3.5 w-3.5 shrink-0 text-[#1F5E45]" />}
                </button>
              );
            })}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

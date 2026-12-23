import { useCallback, useEffect, useRef, useState } from "react";
import { Eraser, Grid, Minus, Pencil, Redo2, Square, Trash2, Undo2 } from "lucide-react";

type ToolMode = "pen" | "line" | "rect" | "eraser";

interface InteractiveCanvasProps {
  seedImageUrl?: string | null;
  onChangeSketch: (dataUrl: string) => void;
}

const CANVAS_W = 960;
const CANVAS_H = 540;

export function InteractiveCanvas({ seedImageUrl, onChangeSketch }: InteractiveCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [tool, setTool] = useState<ToolMode>("pen");
  const [strokeWidth, setStrokeWidth] = useState<number>(3);
  const [showGrid, setShowGrid] = useState<boolean>(true);
  const [history, setHistory] = useState<ImageData[]>([]);
  const [redoStack, setRedoStack] = useState<ImageData[]>([]);

  const isDrawingRef = useRef(false);
  const startPosRef = useRef<{ x: number; y: number }>({ x: 0, y: 0 });
  const snapshotRef = useRef<ImageData | null>(null);
  const lastEmittedUrlRef = useRef<string | null>(null);

  const emitSketch = useCallback(
    (canvas: HTMLCanvasElement) => {
      const url = canvas.toDataURL("image/png");
      lastEmittedUrlRef.current = url;
      onChangeSketch(url);
    },
    [onChangeSketch]
  );

  const fillBackground = useCallback((ctx: CanvasRenderingContext2D) => {
    ctx.fillStyle = "#FAFAF8";
    ctx.fillRect(0, 0, CANVAS_W, CANVAS_H);
  }, []);

  const pushSnapshot = useCallback(() => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;
    const snap = ctx.getImageData(0, 0, CANVAS_W, CANVAS_H);
    setHistory((prev) => [...prev.slice(-24), snap]);
    setRedoStack([]);
    emitSketch(canvas);
  }, [emitSketch]);

  useEffect(() => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;

    // Skip re-seeding when seedImageUrl came from our own canvas stroke/undo/redo
    if (seedImageUrl && seedImageUrl === lastEmittedUrlRef.current) {
      return;
    }

    if (seedImageUrl) {
      const img = new Image();
      img.onload = () => {
        ctx.clearRect(0, 0, CANVAS_W, CANVAS_H);
        ctx.drawImage(img, 0, 0, CANVAS_W, CANVAS_H);
        const snap = ctx.getImageData(0, 0, CANVAS_W, CANVAS_H);
        setHistory([snap]);
        setRedoStack([]);
      };
      img.src = seedImageUrl;
    } else {
      fillBackground(ctx);
      const snap = ctx.getImageData(0, 0, CANVAS_W, CANVAS_H);
      setHistory([snap]);
      setRedoStack([]);
    }
  }, [seedImageUrl, fillBackground]);

  const getCoords = (e: React.PointerEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current!;
    const rect = canvas.getBoundingClientRect();
    return {
      x: ((e.clientX - rect.left) / rect.width) * CANVAS_W,
      y: ((e.clientY - rect.top) / rect.height) * CANVAS_H,
    };
  };

  const handlePointerDown = (e: React.PointerEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;
    canvas.setPointerCapture(e.pointerId);

    const pos = getCoords(e);
    isDrawingRef.current = true;
    startPosRef.current = pos;
    snapshotRef.current = ctx.getImageData(0, 0, CANVAS_W, CANVAS_H);

    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.strokeStyle = tool === "eraser" ? "#FAFAF8" : "#22272D";
    ctx.lineWidth = tool === "eraser" ? strokeWidth * 5 : strokeWidth;

    if (tool === "pen" || tool === "eraser") {
      ctx.beginPath();
      ctx.moveTo(pos.x, pos.y);
      ctx.lineTo(pos.x + 0.01, pos.y + 0.01);
      ctx.stroke();
    }
  };

  const handlePointerMove = (e: React.PointerEvent<HTMLCanvasElement>) => {
    if (!isDrawingRef.current) return;
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;

    const pos = getCoords(e);
    if (tool === "pen" || tool === "eraser") {
      ctx.lineTo(pos.x, pos.y);
      ctx.stroke();
    } else if (snapshotRef.current) {
      ctx.putImageData(snapshotRef.current, 0, 0);
      ctx.beginPath();
      if (tool === "line") {
        ctx.moveTo(startPosRef.current.x, startPosRef.current.y);
        ctx.lineTo(pos.x, pos.y);
      } else if (tool === "rect") {
        ctx.rect(
          startPosRef.current.x,
          startPosRef.current.y,
          pos.x - startPosRef.current.x,
          pos.y - startPosRef.current.y
        );
      }
      ctx.stroke();
    }
  };

  const handlePointerUp = () => {
    if (!isDrawingRef.current) return;
    isDrawingRef.current = false;
    pushSnapshot();
  };

  const handleUndo = () => {
    if (history.length <= 1) return;
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;
    const current = history[history.length - 1];
    const previous = history[history.length - 2];
    ctx.putImageData(previous, 0, 0);
    setHistory((prev) => prev.slice(0, -1));
    setRedoStack((prev) => [...prev, current]);
    emitSketch(canvas);
  };

  const handleRedo = () => {
    if (redoStack.length === 0) return;
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;
    const next = redoStack[redoStack.length - 1];
    ctx.putImageData(next, 0, 0);
    setRedoStack((prev) => prev.slice(0, -1));
    setHistory((prev) => [...prev, next]);
    emitSketch(canvas);
  };

  const handleClear = () => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;
    fillBackground(ctx);
    pushSnapshot();
  };

  const tools: { id: ToolMode; label: string; icon: typeof Pencil }[] = [
    { id: "pen", label: "Pen", icon: Pencil },
    { id: "line", label: "Wall / Line", icon: Minus },
    { id: "rect", label: "Desk / Frame", icon: Square },
    { id: "eraser", label: "Eraser", icon: Eraser },
  ];

  return (
    <div className="space-y-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#DCE2DB] bg-[#F7F9F6] p-1.5">
        <div className="flex items-center gap-1">
          {tools.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              onClick={() => setTool(id)}
              title={label}
              className={`flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs font-medium transition ${
                tool === id
                  ? "bg-[#1F5E45] text-white shadow-xs"
                  : "text-[#4D575F] hover:bg-white"
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">{label}</span>
            </button>
          ))}
        </div>

        <div className="flex items-center gap-1.5">
          <select
            aria-label="Stroke width"
            value={strokeWidth}
            onChange={(e) => setStrokeWidth(Number(e.target.value))}
            className="rounded-lg border border-[#DCE2DB] bg-white px-2 py-1 text-xs font-medium text-[#1F2A30]"
          >
            <option value={2}>Fine (2px)</option>
            <option value={3}>Medium (3px)</option>
            <option value={5}>Bold (5px)</option>
          </select>

          <button
            type="button"
            onClick={() => setShowGrid((g) => !g)}
            title="Toggle drafting grid"
            aria-pressed={showGrid}
            className={`rounded-lg p-1.5 text-xs transition ${
              showGrid ? "bg-[#E8F2ED] text-[#1F5E45]" : "text-[#5C666E] hover:bg-white"
            }`}
          >
            <Grid className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={handleUndo}
            disabled={history.length <= 1}
            title="Undo"
            className="rounded-lg p-1.5 text-[#4D575F] hover:bg-white disabled:opacity-35"
          >
            <Undo2 className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={handleRedo}
            disabled={redoStack.length === 0}
            title="Redo"
            className="rounded-lg p-1.5 text-[#4D575F] hover:bg-white disabled:opacity-35"
          >
            <Redo2 className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={handleClear}
            title="Clear canvas"
            className="rounded-lg p-1.5 text-[#B43D3D] hover:bg-red-50"
          >
            <Trash2 className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      <div className="relative overflow-hidden rounded-xl border border-[#DCE2DB] bg-[#FAFAF8] shadow-inner">
        <canvas
          ref={canvasRef}
          width={CANVAS_W}
          height={CANVAS_H}
          onPointerDown={handlePointerDown}
          onPointerMove={handlePointerMove}
          onPointerUp={handlePointerUp}
          onPointerCancel={handlePointerUp}
          className="block aspect-video w-full cursor-crosshair touch-none"
        />
        {showGrid && (
          <div
            aria-hidden="true"
            style={{
              backgroundImage:
                "linear-gradient(to right, rgba(31, 94, 69, 0.14) 1px, transparent 1px), linear-gradient(to bottom, rgba(31, 94, 69, 0.14) 1px, transparent 1px)",
              backgroundSize: "40px 40px",
            }}
            className="pointer-events-none absolute inset-0"
          />
        )}
      </div>
    </div>
  );
}

"""SQLite + local filesystem persistence for renders and stakeholder approval pins."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from uuid import uuid4

from PIL import Image

from .config import DB_PATH, RENDERS_DIR
from .schemas import ApprovalStatus, PinComment, RenderMetrics, RenderRecord


class RenderStorage:
    """Persists generated renders, metadata, and stakeholder pin comments."""

    def __init__(self, db_path: Path = DB_PATH, renders_dir: Path = RENDERS_DIR) -> None:
        self.db_path = db_path
        self.renders_dir = renders_dir
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.renders_dir.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS renders (
                    id TEXT PRIMARY KEY,
                    project_name TEXT NOT NULL,
                    style_id TEXT NOT NULL,
                    style_label TEXT NOT NULL,
                    lighting_id TEXT NOT NULL,
                    lighting_label TEXT NOT NULL,
                    flooring TEXT NOT NULL,
                    partition_type TEXT NOT NULL,
                    greenery_level TEXT NOT NULL,
                    structure_fidelity REAL NOT NULL,
                    photorealism INTEGER NOT NULL,
                    seed INTEGER NOT NULL,
                    custom_notes TEXT NOT NULL,
                    prompt_used TEXT NOT NULL,
                    engine_used TEXT NOT NULL,
                    engine_mode_label TEXT NOT NULL,
                    is_photoreal_ai INTEGER NOT NULL DEFAULT 0,
                    sketch_file TEXT NOT NULL,
                    render_file TEXT NOT NULL,
                    metrics_json TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'in_review',
                    reviewer TEXT NOT NULL DEFAULT 'Pending Stakeholder',
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS comments (
                    id TEXT PRIMARY KEY,
                    render_id TEXT NOT NULL,
                    x_pct REAL NOT NULL,
                    y_pct REAL NOT NULL,
                    author TEXT NOT NULL,
                    role TEXT NOT NULL,
                    comment TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(render_id) REFERENCES renders(id) ON DELETE CASCADE
                )
                """
            )
            cols = {r[1] for r in conn.execute("PRAGMA table_info(renders)").fetchall()}
            if "is_photoreal_ai" not in cols:
                conn.execute(
                    "ALTER TABLE renders ADD COLUMN is_photoreal_ai INTEGER NOT NULL DEFAULT 0"
                )
            conn.commit()

    def save_render(
        self,
        *,
        sketch_img: Image.Image,
        render_img: Image.Image,
        project_name: str,
        style_id: str,
        style_label: str,
        lighting_id: str,
        lighting_label: str,
        flooring: str,
        partition_type: str,
        greenery_level: str,
        structure_fidelity: float,
        photorealism: int,
        seed: int,
        custom_notes: str,
        prompt_used: str,
        engine_used: str,
        engine_mode_label: str,
        is_photoreal_ai: bool,
        metrics: RenderMetrics,
    ) -> RenderRecord:
        render_id = uuid4().hex[:12]
        sketch_file = f"{render_id}_sketch.png"
        render_file = f"{render_id}_render.png"

        sketch_img.convert("RGB").save(self.renders_dir / sketch_file, format="PNG")
        render_img.convert("RGB").save(self.renders_dir / render_file, format="PNG")

        created_at = datetime.now(timezone.utc).isoformat()
        status: ApprovalStatus = "in_review"
        reviewer = "Awaiting Approval"

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO renders (
                    id, project_name, style_id, style_label, lighting_id, lighting_label,
                    flooring, partition_type, greenery_level, structure_fidelity, photorealism,
                    seed, custom_notes, prompt_used, engine_used, engine_mode_label, is_photoreal_ai,
                    sketch_file, render_file, metrics_json, status, reviewer, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    render_id,
                    project_name,
                    style_id,
                    style_label,
                    lighting_id,
                    lighting_label,
                    flooring,
                    partition_type,
                    greenery_level,
                    structure_fidelity,
                    photorealism,
                    seed,
                    custom_notes,
                    prompt_used,
                    engine_used,
                    engine_mode_label,
                    1 if is_photoreal_ai else 0,
                    sketch_file,
                    render_file,
                    metrics.model_dump_json(),
                    status,
                    reviewer,
                    created_at,
                ),
            )
            conn.commit()

        return self.get_render(render_id)  # type: ignore[return-value]

    def _row_to_record(self, row: sqlite3.Row, comments: list[PinComment]) -> RenderRecord:
        return RenderRecord(
            id=row["id"],
            project_name=row["project_name"],
            style_id=row["style_id"],
            style_label=row["style_label"],
            lighting_id=row["lighting_id"],
            lighting_label=row["lighting_label"],
            flooring=row["flooring"],
            partition_type=row["partition_type"],
            greenery_level=row["greenery_level"],
            structure_fidelity=row["structure_fidelity"],
            photorealism=row["photorealism"],
            seed=row["seed"],
            custom_notes=row["custom_notes"],
            prompt_used=row["prompt_used"],
            engine_used=row["engine_used"],
            engine_mode_label=row["engine_mode_label"],
            is_photoreal_ai=bool(row["is_photoreal_ai"]),
            sketch_url=f"/api/files/{row['sketch_file']}",
            render_url=f"/api/files/{row['render_file']}",
            metrics=RenderMetrics.model_validate(json.loads(row["metrics_json"])),
            status=row["status"],
            reviewer=row["reviewer"],
            created_at=row["created_at"],
            comments=comments,
        )

    def _get_comments(self, conn: sqlite3.Connection, render_id: str) -> list[PinComment]:
        rows = conn.execute(
            "SELECT * FROM comments WHERE render_id = ? ORDER BY created_at ASC",
            (render_id,),
        ).fetchall()
        return [
            PinComment(
                id=r["id"],
                render_id=r["render_id"],
                x_pct=r["x_pct"],
                y_pct=r["y_pct"],
                author=r["author"],
                role=r["role"],
                comment=r["comment"],
                created_at=r["created_at"],
            )
            for r in rows
        ]

    def list_renders(self, limit: int = 30) -> list[RenderRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM renders ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [self._row_to_record(r, self._get_comments(conn, r["id"])) for r in rows]

    def get_render(self, render_id: str) -> Optional[RenderRecord]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM renders WHERE id = ?", (render_id,)).fetchone()
            if row is None:
                return None
            return self._row_to_record(row, self._get_comments(conn, render_id))

    def update_status(
        self, render_id: str, status: ApprovalStatus, reviewer: str
    ) -> Optional[RenderRecord]:
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE renders SET status = ?, reviewer = ? WHERE id = ?",
                (status, reviewer, render_id),
            )
            if cur.rowcount == 0:
                return None
            if status == "approved":
                conn.execute("DELETE FROM comments WHERE render_id = ?", (render_id,))
            conn.commit()
        return self.get_render(render_id)

    def add_comment(
        self,
        render_id: str,
        *,
        x_pct: float,
        y_pct: float,
        author: str,
        role: str,
        comment: str,
    ) -> Optional[PinComment]:
        with self._connect() as conn:
            exists = conn.execute("SELECT 1 FROM renders WHERE id = ?", (render_id,)).fetchone()
            if not exists:
                return None
            cid = uuid4().hex[:10]
            created_at = datetime.now(timezone.utc).isoformat()
            conn.execute(
                """
                INSERT INTO comments (id, render_id, x_pct, y_pct, author, role, comment, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (cid, render_id, x_pct, y_pct, author, role, comment, created_at),
            )
            conn.execute(
                "UPDATE renders SET status = 'changes_requested', reviewer = ? WHERE id = ?",
                (author, render_id),
            )
            conn.commit()
            return PinComment(
                id=cid,
                render_id=render_id,
                x_pct=x_pct,
                y_pct=y_pct,
                author=author,
                role=role,
                comment=comment,
                created_at=created_at,
            )

    def delete_render(self, render_id: str) -> bool:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT sketch_file, render_file FROM renders WHERE id = ?", (render_id,)
            ).fetchone()
            if row is None:
                return False
            conn.execute("DELETE FROM comments WHERE render_id = ?", (render_id,))
            conn.execute("DELETE FROM renders WHERE id = ?", (render_id,))
            conn.commit()

        for fname in (row["sketch_file"], row["render_file"]):
            fpath = self.renders_dir / fname
            if fpath.exists():
                fpath.unlink()
        return True


storage = RenderStorage()

"""End-to-end backend tests for OfficeVision AI API and PyTorch ML pipeline."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.main import app  # noqa: E402

client = TestClient(app)


def test_health_and_presets() -> None:
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

    presets = client.get("/api/presets")
    assert presets.status_code == 200
    body = presets.json()
    assert len(body["styles"]) >= 5
    assert len(body["lighting"]) >= 4


def test_samples_and_full_render_approval_workflow() -> None:
    samples_res = client.get("/api/samples")
    assert samples_res.status_code == 200
    samples = samples_res.json()
    assert len(samples) >= 4

    sample = samples[0]
    render_res = client.post(
        "/api/render",
        json={
            "sketch_base64": sample["sketch_data_url"],
            "style_id": sample["recommended_style"],
            "lighting_id": sample["recommended_lighting"],
            "flooring": "warm-oak",
            "partition_type": "black-steel-glass",
            "greenery_level": "high",
            "structure_fidelity": 0.88,
            "photorealism": 9,
            "seed": 42,
            "project_name": "Pytest HQ Studio",
            "engine": "local",
        },
    )
    assert render_res.status_code == 200
    record = render_res.json()
    rid = record["id"]
    assert record["render_data_url"].startswith("data:image/png;base64,")
    assert record["metrics"]["edge_preservation"] >= 45.0
    assert record["status"] == "in_review"
    assert record["is_photoreal_ai"] is False

    # Stakeholder pin comment
    pin_res = client.post(
        f"/api/renders/{rid}/comments",
        json={
            "x_pct": 45.0,
            "y_pct": 60.0,
            "author": "Sarah Chen",
            "role": "VP Workplace",
            "comment": "Approve warm oak ceiling slats and glass partition framing.",
        },
    )
    assert pin_res.status_code == 200
    assert pin_res.json()["author"] == "Sarah Chen"

    # Posting a spatial pin automatically flags the render as changes_requested
    get_res = client.get(f"/api/renders/{rid}")
    assert get_res.status_code == 200
    assert get_res.json()["status"] == "changes_requested"

    # Approval status update clears resolved revision pin notes
    status_res = client.patch(
        f"/api/renders/{rid}/status",
        json={"status": "approved", "reviewer": "Sarah Chen"},
    )
    assert status_res.status_code == 200
    assert status_res.json()["status"] == "approved"
    assert status_res.json()["comments"] == []

    # Verify rendered PNG file endpoint works
    file_res = client.get(record["render_url"])
    assert file_res.status_code == 200
    assert file_res.headers["content-type"] == "image/png"

    # Cleanup test record
    del_res = client.delete(f"/api/renders/{rid}")
    assert del_res.status_code == 200
    assert del_res.json()["deleted"] is True


def test_pytorch_pix2pix_generator_and_discriminator_shapes() -> None:
    import torch
    from ml.model import PatchGANDiscriminator, UNetGenerator

    gen = UNetGenerator()
    disc = PatchGANDiscriminator()
    dummy_sketch = torch.randn(1, 3, 256, 256)
    fake_render = gen(dummy_sketch)
    assert fake_render.shape == (1, 3, 256, 256)
    logits = disc(dummy_sketch, fake_render)
    assert logits.ndim == 4 and logits.shape[0] == 1 and logits.shape[1] == 1


def test_auto_fallback_on_network_error(monkeypatch) -> None:
    from PIL import Image
    from app.engines.router import EngineRouter
    from app.schemas import RenderConfigPayload

    router = EngineRouter()
    monkeypatch.setattr(router.gemini, "is_available", lambda: True)
    monkeypatch.setattr(router.openai, "is_available", lambda: False)
    monkeypatch.setattr(router.replicate, "is_available", lambda: False)
    monkeypatch.setattr(router.huggingface, "is_available", lambda: False)

    def _dns_fail(*args, **kwargs):
        raise RuntimeError("Gemini image generation failed: [Errno 11001] getaddrinfo failed")

    monkeypatch.setattr(router.gemini, "render", _dns_fail)
    monkeypatch.setattr(router.controlnet, "is_available", lambda: True)
    monkeypatch.setattr(
        router.controlnet,
        "render",
        lambda sketch, cfg, prompt: Image.new("RGB", sketch.size, (220, 215, 205)),
    )

    cfg = RenderConfigPayload(engine="auto")
    out, engine_used, mode_label, is_photoreal = router.render(
        Image.new("RGB", (64, 64), (255, 255, 255)), cfg, "test"
    )
    assert out.size == (64, 64)
    assert engine_used == "local-controlnet-lcm"
    assert "Offline Fallback" in mode_label
    assert is_photoreal is True

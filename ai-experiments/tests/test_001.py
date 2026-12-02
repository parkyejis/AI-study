import csv
import importlib.util
import sys
from pathlib import Path

import pandas as pd
from pytest import approx

from common.cost import fal_cost, gemini_cost

EXP_DIR = Path(__file__).parents[1] / "experiments" / "001-image-style-reference-vs-lora"
sys.path.insert(0, str(EXP_DIR))
import shared  # noqa: E402

spec = importlib.util.spec_from_file_location("compare_001", EXP_DIR / "compare.py")
compare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compare)


def test_gemini_cost_splits_prompt_input_and_output():
    cost = gemini_cost("gemini-2.5-flash-image", text_in=1000, image_in=1000, image_out=1290)
    assert cost["cost_prompt"] == approx(0.0003)
    assert cost["cost_input_images"] == approx(0.0003)
    assert cost["cost_output_image"] == approx(0.0387)
    assert cost["cost_total"] == approx(0.0393)
    assert gemini_cost("unknown-model", 1, 1, 1) is None


def test_fal_cost_ignores_prompt_and_charges_megapixels():
    cost = fal_cost("fal-ai/flux-2/edit", input_megapixels=4.0, output_megapixels=1.0)
    assert cost["cost_prompt"] == 0
    assert cost["cost_input_images"] == approx(0.048)
    assert cost["cost_total"] == approx(0.06)
    assert fal_cost("unknown/endpoint", 1.0, 1.0) is None


def test_reference_images_flattened_on_white(tmp_path, monkeypatch):
    from PIL import Image
    Image.new("RGBA", (4, 4), (0, 0, 0, 0)).save(tmp_path / "clear.png")
    monkeypatch.setattr(shared, "REFS_DIR", tmp_path / "refs")

    [path] = shared.reference_images({"style_dir": str(tmp_path), "reference_files": ["clear.png"]})

    assert Image.open(path).getpixel((0, 0)) == (255, 255, 255)


def test_run_all_keeps_my_review_on_rerun(tmp_path):
    config = {"seed": 42, "repeats": 2, "instruction": "style"}
    calls = []

    def fake_generate(prompt, seed):
        calls.append(seed)
        if seed == 43:
            raise RuntimeError("blocked")
        return b"png", {"seconds": 1.5, "cost_prompt": 0, "cost_input_images": 0.01,
                        "cost_output_image": 0.02, "cost_total": 0.03}

    shared.run_all(tmp_path, config, fake_generate)
    review = tmp_path / "review.csv"
    rows = list(csv.DictReader(review.open(encoding="utf-8-sig")))
    assert len(rows) == 9  # 프롬프트 9개 × 성공한 seed 1개
    rows[0]["score"] = "5"
    with review.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=shared.REVIEW_FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    shared.run_all(tmp_path, config, fake_generate)

    rows = list(csv.DictReader(review.open(encoding="utf-8-sig")))
    assert len(rows) == 9 and rows[0]["score"] == "5"
    results = pd.read_csv(tmp_path / "results.csv", encoding="utf-8-sig")
    assert results["error"].notna().sum() == 9
    assert (tmp_path / "outputs" / "INTP_seed42.png").read_bytes() == b"png"


def test_compare_summarize_step_averages_successes_only(tmp_path):
    results = pd.DataFrame([
        {"prompt_id": "t1", "seed": 42, "seconds": 2.0, "cost_prompt": 0.0, "cost_input_images": 0.01,
         "cost_output_image": 0.03, "cost_total": 0.04, "error": None},
        {"prompt_id": "t1", "seed": 43, "seconds": None, "cost_prompt": None, "cost_input_images": None,
         "cost_output_image": None, "cost_total": None, "error": "blocked"},
    ])
    review = pd.DataFrame([{"prompt_id": "t1", "seed": 42, "score": 4}])

    row = compare.summarize_step(results, review)

    assert row["images"] == 1 and row["failed"] == 1
    assert row["cost_total"] == approx(0.04) and row["score"] == 4
    compare.plot(pd.DataFrame([{"step": "Gemini", **row}]), tmp_path / "chart.png")
    assert (tmp_path / "chart.png").exists()

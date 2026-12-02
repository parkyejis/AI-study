"""각 단계·실행(runs/<실행 이름>/)의 results.csv(자동 기록) + review.csv(내 점수)를 모아 비교표와 막대그래프를 만든다.

사용 (ai-experiments/ 에서): uv run python experiments/001-image-style-reference-vs-lora/compare.py
결과: comparison/summary.csv, comparison/comparison.png
"""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

EXP_DIR = Path(__file__).resolve().parent
OUT_DIR = EXP_DIR / "comparison"

# 비교할 단계: 그래프 이름 -> 폴더. 03, 04 단계를 만들면 여기에 추가
STEPS = {
    "Gemini": "01_gemini_reference",
    "FLUX": "02_flux_reference",
}
COST_PARTS = {
    "cost_prompt": "prompt text",
    "cost_input_images": "input images",
    "cost_output_image": "output image",
}


def summarize_step(results: pd.DataFrame, review: pd.DataFrame) -> dict:
    """한 단계의 장당 평균 시간·비용(항목별)·점수."""
    ok = results[results["error"].isna()]
    merged = ok.merge(review[["prompt_id", "seed", "score"]], on=["prompt_id", "seed"], how="left")
    return {
        "images": len(ok),
        "failed": len(results) - len(ok),
        "seconds": merged["seconds"].mean(),
        **{part: merged[part].mean() for part in COST_PARTS},
        "cost_total": merged["cost_total"].mean(),
        "score": merged["score"].mean(),  # 아직 채점 안 했으면 비어 있음
    }


def load_summary() -> pd.DataFrame:
    rows = []
    for name, folder in STEPS.items():
        for run in sorted((EXP_DIR / folder / "runs").glob("*/results.csv")):
            results = pd.read_csv(run, encoding="utf-8-sig")
            review = pd.read_csv(run.with_name("review.csv"), encoding="utf-8-sig")
            rows.append({"step": f"{name}\n{run.parent.name}", **summarize_step(results, review)})
    if not rows:
        raise SystemExit("비교할 결과가 없습니다. 먼저 각 단계의 run.py를 실행하세요.")
    return pd.DataFrame(rows).round(4)


def plot(summary: pd.DataFrame, path: Path) -> None:
    fig, (ax_time, ax_cost, ax_score) = plt.subplots(1, 3, figsize=(16, 5))
    names = summary["step"]

    ax_time.bar(names, summary["seconds"])
    ax_time.set_title("time per image (s)")

    bottom = pd.Series(0.0, index=summary.index)
    for part, label in COST_PARTS.items():
        ax_cost.bar(names, summary[part], bottom=bottom, label=label)
        bottom += summary[part].fillna(0)
    ax_cost.set_title("cost per image ($)")
    ax_cost.legend()

    ax_score.bar(names, summary["score"].fillna(0))
    ax_score.set_ylim(0, 5)
    ax_score.set_title("my score (1-5)")

    fig.tight_layout()
    fig.savefig(path, dpi=150)


def main() -> None:
    summary = load_summary()
    OUT_DIR.mkdir(exist_ok=True)
    summary.to_csv(OUT_DIR / "summary.csv", index=False, encoding="utf-8-sig")
    plot(summary, OUT_DIR / "comparison.png")
    print(summary.to_string(index=False))
    print(f"\n저장: {OUT_DIR / 'summary.csv'}, {OUT_DIR / 'comparison.png'}")


if __name__ == "__main__":
    main()

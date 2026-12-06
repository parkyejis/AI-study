"""01·02 단계가 같이 쓰는 코드: 설정·프롬프트·예시 이미지 읽기, 반복 실행, 결과 저장.

실행할 때마다 각 단계 폴더의 runs/<실행 이름>/ 에 이런 파일이 생긴다.
실행 이름은 config의 mode + 실행 시각 (예: 3_model_prompts_20261206-153000). 실행마다 새 폴더라 덮어쓰지 않는다.
- prompts_sent.txt  실제로 보낸 프롬프트 전문
- outputs/*.png  생성된 이미지 (git에 안 올라감)
- results.csv    자동 기록: 이미지별 시간, 비용(프롬프트/입력 이미지/출력 이미지), 오류
- review.csv     내가 작성: 이미지별 점수(1~5), 메모. 다시 실행해도 적은 내용은 지워지지 않음
"""

import csv
import json
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

import yaml
from PIL import Image

EXP_DIR = Path(__file__).resolve().parent
ROOT = EXP_DIR.parents[1]
REFS_DIR = ROOT / "outputs" / "001_refs"
RESULT_FIELDS = ["prompt_id", "seed", "file", "seconds",
                 "cost_prompt", "cost_input_images", "cost_output_image", "cost_total", "error"]
REVIEW_FIELDS = ["prompt_id", "seed", "file", "score", "memo"]
MODES = ("1_images_only", "2_with_descriptions", "3_model_prompts")

# (프롬프트, seed) -> (이미지 바이트, 호출 기록)
Generate = Callable[[str, int], tuple[bytes, dict]]


def load_config() -> dict:
    return yaml.safe_load((EXP_DIR / "config.yaml").read_text(encoding="utf-8"))


def reference_images(config: dict) -> list[Path]:
    """config의 예시 이미지를 흰 배경으로 합쳐 outputs/001_refs/에 저장하고 그 경로를 반환.

    투명 배경 PNG는 AI에 따라 검은 배경으로 보일 수 있어서, 원본처럼 흰 배경으로 맞춘다.
    """
    folder = (ROOT / config["style_dir"]).resolve()
    names = config["reference_files"]
    missing = [name for name in names if not (folder / name).exists()]
    if missing:
        raise SystemExit(f"예시 이미지가 없습니다: {missing} ({folder})")

    REFS_DIR.mkdir(parents=True, exist_ok=True)
    paths = []
    for name in names:
        target = REFS_DIR / f"{Path(name).stem}.png"
        with Image.open(folder / name) as image:
            on_white = Image.new("RGBA", image.size, "white")
            on_white.alpha_composite(image.convert("RGBA"))
            on_white.convert("RGB").save(target)
        paths.append(target)
    return paths


def run_name(config: dict) -> str:
    """결과 폴더 이름 = config의 mode (1_images_only / 2_with_descriptions / 3_model_prompts)"""
    mode = config["mode"]
    if mode not in MODES:
        raise SystemExit(f"config.yaml의 mode가 잘못됨: {mode} (가능: {', '.join(MODES)})")
    return mode


def build_prompt(config: dict, refs: list[Path], model: str) -> str:
    """1차: instruction + user_prompt / 2차: + 이미지별 설명 / 3차: 모델별 전용 프롬프트(config[model]['prompt'])"""
    mode = run_name(config)
    if mode == "3_model_prompts":
        return config[model]["prompt"].replace("{persona}", config["persona"])
    if mode == "1_images_only":
        return f"{config['instruction']}\n\nCat to draw: {config['user_prompt']}"

    items = json.loads((EXP_DIR / "prompts.json").read_text(encoding="utf-8"))
    descriptions = {Path(item["file"]).stem: item["description"] for item in items}
    missing = [p.name for p in refs if p.stem not in descriptions]
    if missing:
        raise SystemExit(f"prompts.json에 설명이 없는 예시 이미지: {missing}")
    lines = "\n".join(f"Example image {i}: {descriptions[p.stem]}" for i, p in enumerate(refs, 1))
    return f"{config['instruction_with_descriptions']}\n\n{lines}\n\nCat to draw: {config['user_prompt']}"


def run_all(step_dir: Path, config: dict, refs: list[Path], generate: Generate, model: str) -> None:
    """프롬프트 하나로 repeats장(기본 1장) 생성하고 runs/<실행 이름>/에 저장."""
    # 실행마다 시각을 붙인 새 폴더 → 이전 실행 결과를 덮어쓰지 않음
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = step_dir / "runs" / f"{run_name(config)}_{stamp}"
    out_dir = run_dir / "outputs"
    out_dir.mkdir(parents=True)
    print(f"실행: {run_dir.name} / seed {config['seed']}부터 {config['repeats']}장")

    prompt = build_prompt(config, refs, model)
    (run_dir / "prompts_sent.txt").write_text(prompt, encoding="utf-8")
    rows = [_generate_one(generate, out_dir, "user", prompt, config["seed"] + i)
            for i in range(config["repeats"])]

    _write_csv(run_dir / "results.csv", RESULT_FIELDS, rows)
    _add_review_rows(run_dir / "review.csv", rows)
    total = sum(r["cost_total"] or 0 for r in rows)
    print(f"\n완료: 예상 총비용 ${total:.4f} (실제 차감액은 대시보드에서 확인)")
    print(f"이미지: {out_dir}\n점수 적을 곳: {run_dir / 'review.csv'}")


def _generate_one(generate: Generate, out_dir: Path, prompt_id: str, prompt: str, seed: int) -> dict:
    name = f"{prompt_id}_seed{seed}.png"
    row = dict.fromkeys(RESULT_FIELDS, "") | {"prompt_id": prompt_id, "seed": seed, "file": name}
    try:
        image, record = generate(prompt, seed)
        (out_dir / name).write_bytes(image)
        row |= {k: record.get(k, "") for k in RESULT_FIELDS if k in record}
        print(f"OK   {name}  {record['seconds']}s  ${record.get('cost_total')}")
    except Exception as e:  # 한 장 실패해도 나머지는 계속, 원인은 results.csv에 남김
        row["error"] = f"{type(e).__name__}: {e}"
        print(f"FAIL {name}  {row['error']}")
    return row


def _write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig: 엑셀에서 한글 안 깨짐
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _add_review_rows(path: Path, rows: list[dict]) -> None:
    """새 이미지 줄만 추가. 이미 적은 점수·메모는 그대로 둔다."""
    existing = []
    if path.exists():
        with path.open(encoding="utf-8-sig") as f:
            existing = list(csv.DictReader(f))
    done = {(r["prompt_id"], str(r["seed"])) for r in existing}
    new = [
        {"prompt_id": r["prompt_id"], "seed": r["seed"], "file": r["file"], "score": "", "memo": ""}
        for r in rows
        if not r["error"] and (r["prompt_id"], str(r["seed"])) not in done
    ]
    _write_csv(path, REVIEW_FIELDS, existing + new)

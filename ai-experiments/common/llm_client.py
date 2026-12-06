"""생성 API 호출 + 시간·토큰·비용을 outputs/calls.jsonl에 한 줄씩 기록."""

import json
import mimetypes
import time
from datetime import datetime, timezone
from pathlib import Path

import fal_client
import httpx
from dotenv import load_dotenv
from google import genai
from google.genai import types

from common.cost import fal_cost, gemini_cost

ROOT = Path(__file__).resolve().parent.parent
LOG_PATH = ROOT / "outputs" / "calls.jsonl"

load_dotenv(ROOT / ".env")

_gemini: genai.Client | None = None


def _gemini_client() -> genai.Client:
    # FLUX만 돌릴 때는 GEMINI_API_KEY가 없어도 되도록 처음 쓸 때 만든다
    global _gemini
    if _gemini is None:
        _gemini = genai.Client()
    return _gemini


def gemini_image(model: str, prompt: str, images: list[Path], *,
                 seed: int | None = None, tag: str = "") -> tuple[bytes, dict]:
    """예시 이미지 + 프롬프트로 이미지 한 장 생성. (이미지 바이트, 기록) 반환."""
    parts = [types.Part.from_bytes(data=p.read_bytes(), mime_type=_mime(p)) for p in images]
    start = time.perf_counter()
    response = _gemini_client().models.generate_content(
        model=model,
        contents=[*parts, prompt],
        config=types.GenerateContentConfig(response_modalities=["IMAGE"], seed=seed),
    )
    seconds = time.perf_counter() - start

    usage = response.usage_metadata
    tokens = {
        "tokens_prompt": _tokens_of(usage.prompt_tokens_details, "TEXT"),
        "tokens_input_images": _tokens_of(usage.prompt_tokens_details, "IMAGE"),
        "tokens_output_image": usage.candidates_token_count or 0,
    }
    cost = gemini_cost(model, *tokens.values()) or {}
    record = _log(tag=tag, provider="gemini", model=model, seconds=seconds, **tokens, **cost)

    image = next((p.inline_data.data for p in response.parts or [] if p.inline_data), None)
    if image is None:
        reason = response.prompt_feedback or (response.candidates and response.candidates[0].finish_reason)
        raise RuntimeError(f"Gemini가 이미지를 반환하지 않음: {reason}")
    return image, record


def fal_run(endpoint: str, arguments: dict, *, input_megapixels: float = 0.0,
            tag: str = "") -> tuple[dict, dict]:
    """fal.ai 엔드포인트 실행 (큐 대기 시간 포함). (결과, 기록) 반환."""
    start = time.perf_counter()
    result = fal_client.subscribe(endpoint, arguments=arguments)
    seconds = time.perf_counter() - start

    output_megapixels = sum(img["width"] * img["height"] for img in result["images"]) / 1_000_000
    cost = fal_cost(endpoint, input_megapixels, output_megapixels) or {}
    record = _log(tag=tag, provider="fal", model=endpoint, seconds=seconds,
                  input_megapixels=input_megapixels, output_megapixels=round(output_megapixels, 3), **cost)
    return result, record


def upload(path: Path) -> str:
    """로컬 파일을 fal 저장소에 올리고 URL 반환."""
    return fal_client.upload_file(str(path))


def download(url: str) -> bytes:
    # urllib은 Windows에서 CA를 못 찾아 SSL 실패 → certifi를 쓰는 httpx 사용
    response = httpx.get(url, timeout=120, follow_redirects=True)
    response.raise_for_status()
    return response.content


def _tokens_of(details: list | None, modality: str) -> int:
    return sum(d.token_count or 0 for d in details or [] if d.modality == modality)


def _mime(path: Path) -> str:
    mime, _ = mimetypes.guess_type(path.name)
    if mime is None or not mime.startswith("image/"):
        raise ValueError(f"이미지 파일이 아님: {path}")
    return mime


def _log(**fields) -> dict:
    record = {"time": datetime.now(timezone.utc).isoformat(), **fields}
    record["seconds"] = round(record["seconds"], 2)
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record

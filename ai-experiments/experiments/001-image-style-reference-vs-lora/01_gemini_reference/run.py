"""01. Gemini에 예시 이미지 + 프롬프트를 보내 이미지 생성.

사용 (ai-experiments/ 에서): uv run python experiments/001-image-style-reference-vs-lora/01_gemini_reference/run.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))  # 001 폴더의 shared.py를 불러오기 위해

from common import llm_client  # noqa: E402
from shared import load_config, reference_images, run_all  # noqa: E402


def main() -> None:
    config = load_config()
    model = config["gemini"]["model"]
    refs = reference_images(config)
    print(f"Gemini {model} / 예시 이미지 {len(refs)}장")

    def generate(prompt: str, seed: int) -> tuple[bytes, dict]:
        # 예시 이미지는 매 호출마다 같이 보낸다 (그래서 매번 입력 이미지 비용이 든다)
        return llm_client.gemini_image(model, prompt, refs, seed=seed, tag="001-01-gemini")

    run_all(HERE, config, refs, generate, "gemini")


if __name__ == "__main__":
    main()

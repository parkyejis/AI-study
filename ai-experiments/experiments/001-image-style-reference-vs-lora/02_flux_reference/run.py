"""02. fal.ai FLUX.2 [dev] edit에 예시 이미지 + 프롬프트를 보내 이미지 생성.

사용 (ai-experiments/ 에서): uv run python experiments/001-image-style-reference-vs-lora/02_flux_reference/run.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))  # 001 폴더의 shared.py를 불러오기 위해

from common import llm_client  # noqa: E402
from shared import load_config, reference_images, run_all  # noqa: E402

INPUT_MEGAPIXELS_PER_IMAGE = 1.0  # fal은 입력 이미지를 1MP로 줄여서 과금


def main() -> None:
    config = load_config()
    flux = config["flux"]
    refs = reference_images(config)
    print(f"FLUX {flux['endpoint']} / 예시 이미지 {len(refs)}장 업로드 중...")
    # 업로드는 처음 한 번만 (업로드 시간은 장당 시간에 포함하지 않음)
    ref_urls = [llm_client.upload(p) for p in refs]

    def generate(prompt: str, seed: int) -> tuple[bytes, dict]:
        result, record = llm_client.fal_run(
            flux["endpoint"],
            {
                "prompt": prompt,
                "image_urls": ref_urls,
                "seed": seed,
                "image_size": flux["image_size"],
                "num_images": 1,
                "output_format": "png",
            },
            input_megapixels=len(ref_urls) * INPUT_MEGAPIXELS_PER_IMAGE,
            tag="001-02-flux",
        )
        # 결과는 URL로 오므로 내려받는다 (다운로드 시간은 장당 시간에 포함하지 않음)
        return llm_client.download(result["images"][0]["url"]), record

    run_all(HERE, config, refs, generate, "flux")


if __name__ == "__main__":
    main()

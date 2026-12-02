"""API 단가 (USD)와 비용 계산. 실험 전에 공식 가격 페이지에서 값을 다시 확인할 것.

- Gemini: https://ai.google.dev/gemini-api/docs/pricing
- fal.ai FLUX.2 edit: https://fal.ai/models/fal-ai/flux-2/edit
"""

GEMINI = {
    # 입력(텍스트·이미지) 토큰 단가, 출력(이미지) 토큰 단가 / 100만 토큰
    "gemini-3.1-flash-image": {"input_per_1m": 0.50, "output_per_1m": 60.00},  # 1K 출력 1120토큰 = $0.067
    "gemini-2.5-flash-image": {"input_per_1m": 0.30, "output_per_1m": 30.00},
    "gemini-3-pro-image-preview": {"input_per_1m": 2.00, "output_per_1m": 120.00},
}

FAL_PER_MEGAPIXEL = {
    # 입력 이미지(각각 1MP로 줄여서 계산)와 출력 이미지 모두 메가픽셀당 과금. 프롬프트 길이는 가격과 무관
    "fal-ai/flux-2/edit": 0.012,
    "fal-ai/flux-2/lora/edit": 0.021,  # 04 단계용 (LoRA 적용 시 단가가 올라감)
}


def gemini_cost(model: str, text_in: int, image_in: int, image_out: int) -> dict | None:
    """토큰 수를 프롬프트 / 입력 이미지 / 출력 이미지 비용으로 나눠 계산. 모르는 모델이면 None."""
    price = GEMINI.get(model)
    if price is None:
        return None
    return _breakdown(
        prompt=text_in * price["input_per_1m"] / 1_000_000,
        input_images=image_in * price["input_per_1m"] / 1_000_000,
        output_image=image_out * price["output_per_1m"] / 1_000_000,
    )


def fal_cost(endpoint: str, input_megapixels: float, output_megapixels: float) -> dict | None:
    """메가픽셀로 입력 이미지 / 출력 이미지 비용 계산. 모르는 엔드포인트면 None."""
    rate = FAL_PER_MEGAPIXEL.get(endpoint)
    if rate is None:
        return None
    return _breakdown(prompt=0.0, input_images=input_megapixels * rate, output_image=output_megapixels * rate)


def _breakdown(prompt: float, input_images: float, output_image: float) -> dict:
    return {
        "cost_prompt": round(prompt, 6),
        "cost_input_images": round(input_images, 6),
        "cost_output_image": round(output_image, 6),
        "cost_total": round(prompt + input_images + output_image, 6),
    }

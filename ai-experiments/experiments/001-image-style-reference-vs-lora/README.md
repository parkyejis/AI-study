# 001. 그림체 재현: 예시 이미지+프롬프트 vs LoRA

## 배경
우리 그림체로 다른 사람의 성격·성향에 맞는 이미지를 뽑아주는 프로그램을 만들기 전에,
그림체를 가장 잘·빠르게·싸게 재현하는 방법을 단계별로 비교한다.

## 단계

| 폴더 | 방법 | 상태 |
|---|---|---|
| `01_gemini_reference/` | Gemini 3.1 Flash Image + 예시 이미지 + 프롬프트 | 준비 완료 |
| `02_flux_reference/` | FLUX.2 [dev] (fal.ai) + 예시 이미지 + 프롬프트 | 준비 완료 |
| `03_flux_lora_train/` | FLUX LoRA 학습 → 가중치 파일 받아서 살펴보기 | 예정 |
| `04_flux_lora_prompt/` | FLUX + LoRA 가중치 + 프롬프트 | 예정 |

01과 02는 같은 프롬프트, 같은 seed, 1024×1024로 생성한다.
예시 이미지: 두 모델 모두 1~4번 4장을 보낸다 (FLUX.2 [dev] 한도 4장, 5~7번은 원본 배경이 검정). 투명 배경은 흰 배경으로 바꿔서 보낸다.

### 보내는 프롬프트 (config.yaml의 `mode`로 전환, 결과는 각각 이미지 1장)

| 실행 | `mode` | 보내는 것 |
|---|---|---|
| 1차 | `1_images_only` | 예시 이미지 4장 + `instruction` + `user_prompt` |
| 2차 | `2_with_descriptions` | 예시 이미지 4장 + `prompts.json`(이미지별 설명) + `instruction_with_descriptions` + `user_prompt` |
| 3차 | `3_model_prompts` | 예시 이미지 4장 + 모델별 전용 프롬프트(`gemini.prompt`: 그림체 상세 + 금지 목록 / `flux.prompt`: 부정문 없이 그림체만 상세) + `persona`(성격만 뭉뚱그린 사용자 입력, 외모는 모델이 정함) |

- `instruction`: 예시 그림체를 따라 그려라 (그림체를 말로 설명하지 않음)
- `instruction_with_descriptions`: 예시 이미지와 아래 설명을 참고해 그림체를 따라 그려라
- `user_prompt`: 받고 싶은 그림. "소심하지만 따뜻한 성격의 대학생 고양이"를 구체화한 한 문장
- 실제로 보낸 프롬프트 전문은 `runs/<실행 이름>/prompts_sent.txt`에 남는다.

## 파일 설명

| 파일 | 하는 일 |
|---|---|
| `config.yaml` | 공통 설정: seed, 생성 장수, 예시 이미지 4장, 실행 모드(`mode`), 지시문 2개, 사용자 작성문(`user_prompt`), 각 AI 모델 이름 |
| `prompts.json` | 2차에서 보내는 예시 이미지 4장 각각의 설명 |
| `shared.py` | 01·02가 같이 쓰는 코드: 설정 읽기, 프롬프트마다 반복 실행, 이미지·CSV 저장 |
| `01_gemini_reference/run.py` | Gemini 호출. 예시 이미지를 매번 같이 보냄 |
| `02_flux_reference/run.py` | FLUX 호출. 예시 이미지를 처음에 한 번 업로드하고 URL로 보냄 |
| `compare.py` | 각 단계 결과를 모아 비교표 + 막대그래프 생성 |
| `../../common/llm_client.py` | 실제 API 호출, 시간 측정, 모든 호출을 `outputs/calls.jsonl`에 기록 |
| `../../common/cost.py` | 단가표, 비용 계산 |

실행하면 각 단계 폴더의 `runs/<실행 이름>/`에 생기는 것 (실행마다 새 폴더: 예 `runs/1_images_only_20261206-153000/`, `runs/2_with_descriptions_20261206-160000/`):

| 파일 | 내용 |
|---|---|
| `prompts_sent.txt` | 실제로 보낸 프롬프트 전문 |
| `outputs/*.png` | 생성된 이미지 (git에 안 올라감) |
| `results.csv` | 자동 기록: 이미지별 시간, 비용(프롬프트 / 입력 이미지 / 출력 이미지), 오류 |
| `review.csv` | **내가 작성**: 이미지별 점수(1~5), 메모. 다시 실행해도 적은 내용은 남음 |

## 측정 항목

| 항목 | 방법 |
|---|---|
| 이미지 결과 | `outputs/` 이미지를 보고 `review.csv`에 점수·메모 작성 |
| 시간 | API 요청~응답까지 초 (자동). FLUX는 대기열 시간 포함, 업로드·다운로드는 제외 |
| 가격 | 아래 참고 (자동 계산 + 대시보드 수동 확인) |

### 가격이 어디서 나오는지 나눠 볼 수 있나?

| | 프롬프트(글자) | 입력 이미지 | 출력 이미지 | 자동 분리 |
|---|---|---|---|---|
| Gemini | 텍스트 토큰 × 단가 | 이미지 토큰 × 단가 | 출력 토큰 × 단가 | **가능**: 응답에 텍스트·이미지 토큰 수가 따로 옴 |
| FLUX (fal.ai) | **0원** (가격과 무관) | 장당 1MP × $0.012 | 메가픽셀 × $0.012 | **계산만 가능**: 응답에 가격 정보가 없어 공식 단가로 계산 |

- `results.csv`의 `cost_prompt`, `cost_input_images`, `cost_output_image` 열이 위 세 가지.
- 둘 다 **실제 차감액은 응답으로 오지 않는다.** 실행 전후 대시보드 사용량(잔액) 차이를 직접 확인해
  아래 결과표의 "실제 차감액"에 적고, 자동 계산 값과 비슷한지 비교한다.
  - Gemini: Google AI Studio / Cloud 결제 화면
  - fal.ai: fal.ai 대시보드 Billing / Usage

## 준비
1. `AI-study/data/raw/style/` 에 우리 그림체 이미지 (config의 `reference_files` 4장 사용)
2. `ai-experiments/.env` 에 `GEMINI_API_KEY`, `FAL_KEY` 입력
3. `common/cost.py` 단가를 공식 가격 페이지와 대조

## 실행 (ai-experiments/ 에서)
```powershell
uv run python experiments/001-image-style-reference-vs-lora/01_gemini_reference/run.py
uv run python experiments/001-image-style-reference-vs-lora/02_flux_reference/run.py
# 각 폴더 runs/<실행 이름>/outputs/ 이미지를 보고 같은 폴더 review.csv 에 점수 작성
# 1차/2차/3차: config.yaml 의 mode 를 바꾸고 위 두 줄 다시 실행 (실행마다 새 폴더)
uv run python experiments/001-image-style-reference-vs-lora/compare.py
```
`compare.py` 결과: `comparison/summary.csv`(비교표), `comparison/comparison.png`(시간 / 가격 항목별 누적 / 내 점수 막대그래프). 모든 단계 × 실행이 한 표에 나온다.

## 결과 (사용자 작성문: 1차 이미지만 vs 2차 이미지+설명)

| | Gemini 1차 | Gemini 2차 | FLUX 1차 | FLUX 2차 |
|---|---|---|---|---|
| 장당 시간(s) | | | | |
| 장당 예상 비용($) | | | | |
| 장당 실제 차감액($, 수동) | | | | |
| 내 점수 평균(1~5) | | | | |
| 실패 수 | | | | |

![비교](comparison/comparison.png)

## 해석

## 결론

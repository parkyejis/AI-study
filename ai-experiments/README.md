# ai-experiments

AI 서비스·모델을 직접 호출해 품질, 시간, 비용을 비교하는 실험 모음.

## 실험 목록

| 번호 | 주제 | 결론 | 링크 |
|------|------|------|------|
| 001 | 그림체 재현: 예시 이미지+프롬프트(Gemini, FLUX) vs LoRA(FLUX) | (진행 중) | [보기](experiments/001-image-style-reference-vs-lora/) |

## 구조

```
pyproject.toml / uv.lock   의존성 (uv로 버전 고정)
.env.example               키 이름만 → 복사해서 .env로 사용
common/
  llm_client.py            API 호출 + 시간·토큰·비용을 outputs/calls.jsonl에 기록
  cost.py                  모델별 단가
experiments/NNN-주제/
  README.md                질문, 방법, 결과표, 해석, 결론
  config.yaml              모델, 프롬프트 파일, seed, 반복 횟수
  prompts.json
  run.py                   실행
  evaluate.py              채점·집계
  results/                 summary.csv, comparison.png (커밋)
data/raw/                  원본 데이터 (커밋 안 함)
outputs/                   생성물·로그 (커밋 안 함)
```

## 시작하기 (이 폴더에서)

```powershell
py -m pip install --user uv     # 처음 한 번
uv sync                         # .venv 생성 + 의존성 설치
copy .env.example .env          # .env에 API 키 입력
```

`uv` 명령을 못 찾으면 `py -m uv`로 실행한다.

- 실행: `uv run python <파일>`
- 테스트: `uv run pytest`
- 라이브러리 추가: `uv add <패키지>` (pyproject.toml, uv.lock 자동 갱신)

## 새 실험 추가

1. `experiments/`에 다음 번호로 폴더 생성 (001 폴더 구조 참고)
2. GitHub 이슈 등록 (🧪 실험 템플릿)
3. `run.py` → 채점 → `evaluate.py`, 실험 README 채우기
4. 위 실험 목록 표에 결론 한 줄 추가

# AI-study

AI 관련 정보를 정리하고, 직접 테스트하며 공부하는 저장소입니다.

## 환경

- Python 3.13
- 가상환경: `.venv`
- 주요 라이브러리: numpy, pandas, matplotlib, seaborn, scikit-learn, jupyter

## 시작하기

```powershell
# 1. 가상환경 생성 (처음 한 번)
py -3.13 -m venv .venv

# 2. 가상환경 활성화
.venv\Scripts\Activate.ps1

# 3. 라이브러리 설치
pip install -r requirements.txt

# 4. 주피터 노트북 실행
jupyter notebook
```

> PowerShell에서 스크립트 실행이 막히면 한 번만 실행: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

## 라이브러리 추가

```powershell
pip install <패키지명>
```

설치 후 `requirements.txt`에 패키지명을 추가합니다.

## 작업 흐름

1. 공부·실험할 내용을 Issue로 등록 (학습 / 실험 / 계획 / 버그 템플릿 선택)
2. 브랜치를 만들어 작업
3. PR 템플릿에 맞춰 정리 후 merge

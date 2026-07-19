# archive/

봇 실행 경로에서 완전히 빠진, 참고용으로만 남겨둔 레거시 코드입니다. `main.py`는 이 폴더의 어떤 것도 import하지 않습니다.

## MGPT2/ + MintyGPT2.py

로컬 distilGPT2 기반 문장생성/질의응답 모듈(`!generation`, `!question`)이었습니다. v0.1.2부터 Gemini 기반 `Gemini/` + `MintyGemini.py`로 대체되었습니다.

내부 import 경로가 예전 루트 레이아웃을 가정하고 있어(`from MintyGPT2 import MGPT2` 등) 이 위치에서는 바로 실행되지 않습니다. 되살리려면: 루트로 다시 옮기고, `main.py`의 `on_ready`에 `MGPT2_Enable` 로딩 분기를 복원하고, ML 의존성(`torch`, `transformers`, `accelerate`)이 아직 `requirements.txt`/`pyproject.toml`에 남아있는지 확인하세요.

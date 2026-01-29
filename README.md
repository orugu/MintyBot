# MintyBot v0.1.0_rc2

Discord 봇 프로젝트 - 음악 재생, 화폐 시스템, GPT-2 기반 텍스트 생성 기능 제공

## 주요 기능

- 🎵 **MintyMusic**: YouTube 음악 재생 및 대기열 관리
- 💰 **MintyCurrency**: 서버 내 화폐 시스템 (작업, 도박, 송금 등)
- 🤖 **MGPT2**: GPT-2 기반 텍스트 생성 및 질의응답
- 🔊 **TTS**: 텍스트 음성 변환 (한국어/영어)
- 📊 **MintyRank**: 사용자 랭킹 시스템

## 환경 설정

`.env` 파일에 다음 내용을 추가하세요:

```bash
# Discord Bot Token
DISCORD_TOKEN=your_discord_token_here
COMMAND_PREFIX=!

# MGPT2 설정
MGPT2_Enable=false  # true로 설정하면 MGPT2 활성화

# MintyBot DB 설정
MINTYBOT_DB_HOST=localhost
MINTYBOT_DB_USER=your_user
MINTYBOT_DB_PASSWORD=your_password
MINTYBOT_DB_DATABASE=mintybot
MINTYBOT_DB_PORT=3306

# MintyRank DB 설정
MINTYRANK_HOST=localhost
MINTYRANK_PORT=3306
MINTYRANK_USER=your_user
MINTYRANK_PASSWORD=your_password
MINTYRANK_DATABASE=mintyrank

# MintyCurrency DB 설정
MINTYCURRENCY_DB_HOST=localhost
MINTYCURRENCY_DB_USER=your_user
MINTYCURRENCY_DB_PASSWORD=your_password
MINTYCURRENCY_DB_DATABASE=mintycurrency
MINTYCURRENCY_DB_PORT=3306
```

## 실행 방법

### Docker Compose (권장)

```bash
docker compose up -d
```

### 로컬 실행

```bash
# 가상환경 활성화 (uv 사용)
uv sync

# 봇 실행
.venv/bin/python main.py
```

## 명령어

### 음악 명령어
- `!join` - 음성 채널 접속
- `!leave` - 음성 채널 퇴장
- `!play <URL>` - 유튜브 음악 재생
- `!pause` - 일시정지
- `!resume` - 재생 재개
- `!skip` - 다음 곡
- `!stop` - 재생 중지 및 대기열 초기화
- `!queue` - 재생 대기열 확인

### 화폐 명령어
- `!register` - 화폐 시스템 등록
- `!daily` - 일일 보너스 획득
- `!money` - 잔액 확인
- `!work` - 일하기
- `!crime` - 범죄 (고위험)
- `!gamble` - 도박
- `!transfer <유저> <금액>` - 송금
- `!leaderboard` - 리더보드

### GPT-2 명령어
- `!generation <텍스트>` - 텍스트 생성
- `!question <질문>` - 질의응답

### 기타 명령어
- `!tts <텍스트>` - 텍스트 음성 변환
- `!help` - 도움말

---

## 패치노트

### v0.1.0_rc2 (2026-01-29)
- 전체 코드 리팩토링 및 정리
- 에러 처리 개선
- import 구조 최적화
- docstring 추가 및 개선
- Dockerfile 최적화
- .gitignore 개선

### v0.1.0
- 각 기능별 코드 정리 및 최적화
- MGPT2 최적화 및 fine tuning 완료
- TTS 기능 실행 불가 버그 수정

### v0.0.3
- MintyCurrency 본격 개발 시작
- Command decorator 정리
- MintyHelp 추가
- MariaDB + SQLAlchemy 사용 시작

### v0.0.2
- MintyRank 기능 추가
- MintyMusic 리팩토링
- MintyGPT2 모델을 distilgpt2로 변경

## 개발 예정
- 관리자 권한 확인 기능 강화
- 추가 커스터마이징 명령어
- 성능 최적화


# MintyBot v0.1.1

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
# MintyBot .env example
# 필수: Discord 봇 토큰
DISCORD_TOKEN=
# 테스트 봇 토큰(선택): BOT_ENV=test/dev일 때 우선 사용
DISCORD_TOKEN_TEST=

# 실행 모드: prod | test | dev | staging
BOT_ENV=prod

# 옵션: 기본값으로 false (모델 로드 토글)
MGPT2_Enable=false

# 봇 명령어 접두사
COMMAND_PREFIX=!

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
### v0.1.1 (2026-03-11)
- DB 안정화: MintyRank 메시지 처리 시 DB 연결/트랜잭션 경로 정리로 연결 runaway 완화
- DB 연결 복구: 메인 DB 연결에 ping/reconnect 로직 추가 및 종료 시 커넥션/엔진 정리 강화
- 토큰 로딩 개선: `BOT_ENV` 기반 토큰 선택(`DISCORD_TOKEN_TEST` 우선) 로직 추가
- Docker 설정 정리: 테스트 환경에서 토큰 주입 경고가 발생하지 않도록 compose 환경 변수 구성 개선
- 화폐 시스템 버그 수정: `!daily` 같은 날 중복 지급/카운트 누적 문제 수정
- 버전 표기 통일: 프로젝트 버전을 `0.1.1`로 통일
  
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


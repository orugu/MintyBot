# MintyBot v0.2.0

Discord 봇 프로젝트 - 음악 재생, 서버별 화폐/레벨/상점 시스템, 모더레이션, Gemini 기반 텍스트 생성 기능 제공

## 주요 기능

- 🎵 **MintyMusic**: YouTube 음악 재생 및 대기열 관리
- 💰 **MintyCurrency**: 서버별 화폐 시스템 (일하기, 송금, 상점 구매 등)
- 📊 **MintyRank**: 서버별 레벨 시스템 + Pillow 기반 레벨 카드 이미지, 상점에서 구매한 색상으로 카드 커스터마이징
- 🛒 **Shop**: 서버별 상점, 구매/인벤토리 지원
- 🛡️ **Moderation**: kick/ban/timeout/warn(자동 누적 제재), 자동모드(욕설/스팸/이미지 필터), 웰컴 메시지
- 🤖 **MintyGemini**: Gemini 기반 텍스트 생성 및 질의응답 (다중 API 키 로테이션 지원, 구 MGPT2는 `archive/`로 이동)
- 🔊 **TTS**: 텍스트 음성 변환 (한국어/영어)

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

# 봇 명령어 접두사
COMMAND_PREFIX=!

# Gemini 설정 (구 MGPT2 대체)
GEMINI_ENABLE=false  # true로 설정하면 Gemini 활성화
GEMINI_API_KEYS=  # 쉼표/공백으로 여러 키 입력 가능 - 쿼터 초과 시 자동 로테이션
GEMINI_MODEL=gemini-2.5-flash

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
# 프로드: 이미지에 구운 코드를 그대로 실행 (재현 가능한 빌드)
docker compose up -d

# 로컬 개발/테스트: 호스트 코드를 bind-mount, BOT_ENV=test
docker compose -f compose.yml -f compose.dev.yml up --build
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

### 화폐 명령어 (서버별로 별도 관리)
- `!register` - 화폐 시스템 등록
- `!daily` - 일일 보너스 획득
- `!money` - 잔액 확인
- `!give` - 일하기
- `!take` - 범죄 (고위험)
- `!transfer <유저> <금액>` - 송금
- `!leaderboard` - 잔액 랭킹
- `!money add/remove @유저 금액` - 서버장 전용, 잔액 지급/차감

### 상점 명령어 (서버별로 별도 관리)
- `!shop view` - 상점 아이템 목록
- `!shop buy <이름>` - 아이템 구매 (잔액 차감 + 인벤토리 추가)
- `!shop inventory` - 보유 아이템 확인
- `!shop add/remove/set` - 서버장 전용, 아이템 관리

### 레벨 명령어 (서버별로 별도 관리)
- `!rank` - 레벨 카드 이미지 (레벨/경험치/순위)
- `!ranktop` - 서버 레벨 랭킹 TOP 10
- `!card color <아이템 이름>` - 상점에서 구매한 색상 프리셋으로 레벨 카드 색 변경

### 모더레이션 / 서버 설정
- `!kick`, `!ban`, `!timeout`, `!warn`, `!warnings`, `!clear` - 각 권한(kick/ban/moderate/manage_messages) 보유자만 사용 가능
- 경고 누적 시 자동 제재(`!settings warnaction`으로 설정) - timeout/kick/ban 중 선택
- `!settings` - 웰컴 메시지, 모더레이션 로그 채널, 레벨업 메시지, 자동모드(욕설/스팸/이미지 필터) 설정

### Gemini 명령어
- `!generation <텍스트>` - 텍스트 생성 (`-voice` 붙이면 TTS로도 재생)
- `!question <질문>` - 질의응답 (`-voice` 붙이면 TTS로도 재생)

### 기타 명령어
- `!tts <텍스트>` - 텍스트 음성 변환
- `!help` - 도움말

---

## 패치노트

### v0.2.0 (2026-07-19)
- **서버별 데이터 분리**: 화폐(`serverinfo`)/상점(`servershopinfo`)/레벨(`user_rank`)이 더 이상 유저당 전역 공유가 아니라 `guild_id` 기준으로 서버마다 독립적으로 관리됨 (기존 데이터는 5개 서버 모두에 1회성 시드)
- **레벨 시스템 재구성**: `mintyrank`를 raw-mariadb에서 SQLAlchemy 비동기 방식으로 전면 재작성, `!ranktop` 리더보드 추가, 레벨업 시 한 메시지에서 여러 레벨을 동시에 올릴 수 있도록 수정
- **레벨 카드**: `!rank`가 텍스트 대신 Pillow로 렌더링한 이미지 카드(아바타/레벨/경험치 바/서버 순위)를 응답. 카드 강조색은 `!card color <아이템>`으로 변경 가능
- **상점 구매/인벤토리**: `!shop buy`/`!shop inventory` 추가. `card_color` 타입 아이템을 상점에 등록하면 유저가 구매해 레벨 카드 색을 바꿀 수 있음
- **모더레이션**: `!kick`/`!ban`/`!timeout`/`!warn`/`!warnings`/`!clear` 추가, 경고 누적 시 자동 제재(timeout/kick/ban) 지원
- **자동모드**: 욕설 필터, 스팸(도배) 필터, 이미지 첨부 필터 - 서버별로 켜고 끌 수 있음
- **웰컴 메시지**: 신규 멤버 입장 시 서버별로 설정한 채널/문구로 환영 메시지 전송 (`{user}`, `{server}` 플레이스홀더 지원)
- **`!settings`**: 웰컴/모더레이션 로그/레벨업 메시지/자동모드/경고 자동제재를 Discord 명령어로 바로 설정 가능
- DB 마이그레이션 스크립트: `scripts/migrate_v0.2.0_guild_scoping.sql` (재실행 안전, 실행 전 3개 DB 전체 백업 완료)

### v0.1.2 (2026-07-19)
- MGPT2 → Gemini 전환: 로컬 distilGPT2 모듈(`MGPT2/`, `MintyGPT2.py`)을 `archive/`로 백업하고, `Gemini/` + `MintyGemini.py`로 `!generation`/`!question` 재구현
- 다중 API 키 로테이션: `GEMINI_API_KEYS`에 쉼표/공백으로 여러 키를 넣으면 레이트리밋(429)/권한 오류(403) 시 자동으로 다음 키로 전환
- Graceful shutdown: `SIGTERM`/`SIGINT` 핸들러 추가 - `docker stop` 시에도 DB 연결/엔진 정리가 확실히 실행되도록 수정
- `!daily` 동시성 버그 수정: 행 잠금(`SELECT ... FOR UPDATE`)을 추가해 짧은 간격의 중복 요청으로도 보너스가 두 번 지급되지 않도록 함
- Docker Compose 정리: 프로드(`compose.yml`)는 이미지에 구운 코드를 그대로 실행하도록 bind-mount 제거(비-root 컨테이너 유저의 호스트 파일 쓰기 권한 문제 해결), 로컬 개발용 `compose.dev.yml` 오버레이 분리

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


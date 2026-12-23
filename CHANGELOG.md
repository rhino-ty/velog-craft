# Changelog

이 스킬의 바뀐 점. 형식은 [Keep a Changelog](https://keepachangelog.com/ko/1.1.0/) 를 느슨하게 따른다.

## [Unreleased]

## [1.2.1] - 2026-12-23

### 바뀜

- ```` ```mermaid ```` 블록은 발행 화면에서 **그림으로 그려지지 않고 코드 글자로 보인다** (2026-12-23 공개 글 3편 19개 블록, 스크립트 실행 뒤 DOM). 렌더러 표 · `SKILL.md` · README 에 적고 `ref/decorations.md` 에 PNG 로 넣는 법을 더했다. 검사 `[lang]` 은 '색을 입히지 않는다' 대신 이 사실과 대안을 알리고, 렌더 재현이 없어도 나온다

### 고침

- 검사 `[terms]` (사용자 단어 목록)가 코드 블록 · 인라인 코드 · HTML 태그 속성 · 한 줄 주석 안에 든 단어를 놓쳤다. 이제 원문 줄을 그대로 본다 (`[leak]` 과 같다). 코드에 흔한 단어를 목록에 넣어 두었다면 '확인할 것' 이 늘 수 있다

## [1.2.0] - 2026-12-23

1.1.0 을 실제 원고로 시험하고 발행 화면을 다시 잰 결과를 반영했다.

### 바뀜

- 원문 유튜브 `<iframe src="https://www.youtube.com/embed/…">` 은 발행 화면에 **남는다** (2026-12-23 공개 글 2편의 서버 HTML, 그중 1편은 스크립트 실행 뒤 DOM 까지). `width` · `height` 만 지워지고 재생기로 그려진다 (폭 1024 화면 768×430, 좁은 화면에서는 폭만 줄어 폭 400 화면 368×430). 렌더러 표 · `SKILL.md` · `ref/decorations.md` · README 를 고치고, 검사기는 유튜브 iframe 의 크기 지정을 '고칠 것' 으로 내지 않고 `[embed]` 참고로 알린다. 썸네일 링크는 그대로 먼저 권한다
- 검사기: 렌더 재현(node 패키지)이 없거나 렌더러가 실패하면 '고칠 것' 맨 위에 그 사실을 낸다 (끝 상태 1). 전에는 '확인할 것' 끝에 한 줄만 남아서, 지워지는 태그를 하나도 안 본 짧은 결과를 통과로 읽기 쉬웠다. 렌더러가 빈 출력을 내도 실패로 본다
- 검사기 `[render]`: 줄 번호를 style 속성별로 찾는다 (형광펜 · 글자색 span 이 서로의 줄 번호를 같이 찍던 것). 빈 체크리스트 `- [ ]` 는 더 이상 '고칠 것' 이 아니다 (화면도 같은 빈 칸. 체크가 지워지는 `- [x]` 는 `[checkbox]` 가 알린다). `<aside>` · `<font>` · `<center>` · 정렬 속성에 대신 쓸 것을 붙였다
- 문체 검사 `[dash]` · `[corner]` · `[italic]` 의 기본을 '고칠 것' 에서 '확인할 것' 으로 내렸다. 남의 글에서는 취향이라 '고칠 것 0 까지 고친다' 에 걸리면 묻지 않은 문장을 고치게 된다. 내 글에서 꼭 고친다면 설정 `"lint": {"error": ["dash", "corner", "italic"]}` 로 올린다
- 검사 수준을 바꿀 수 있다: 설정 `lint.error` · `lint.warn` 과 `--error` · `--warn`
- `snip.py youtube 영상ID "라벨"`: 두 번째 위치 인자를 라벨로 받는다 (전에는 버렸다)
- `velog_api.py series`: 날짜 칸이 시리즈를 마지막으로 고친 날(`updated_at`)이라고 머리줄에 적는다
- 로컬 재현: 유튜브 iframe 의 `title` · `frameborder` 를 남긴다 (실측과 같게)
- 문서: 표의 날짜를 '이 스킬이 잰 기록' 으로 적고, 답에서 표를 '오늘 직접 확인했다' 로 쓰지 말라는 줄을 더했다. 수식 색은 hex 로 쓴다 (이름 색은 지워진다). README 근거 절을 12-23 측정 방법으로. `ref/decorations.md` 외부 서비스 상태를 12-23 으로 (github-readme-stats 가 다시 응답한다)

### 추가

- 검사 `[leak]` (확인할 것): 사용자 단어 목록이 없어도 누구에게나 위험한 꼴을 본다. 사설 IP · AWS 액세스 키 · AWS 계정 번호(ARN 이나 계정이라는 말 옆) · Slack · Discord 웹훅 · GitHub 토큰 · `sk-` API 키 · 개인 키 · `internal` · `corp` 호스트 · 메일 주소. 코드 블록 안도 본다
- 검사 `[comment]` (확인할 것): HTML 주석 `<!-- -->`. 화면에는 안 보여도 원문 마크다운이 공개 API 로 읽힌다
- 검사 `[wrap]` (확인할 것): 문단 중간의 줄바꿈. 깃허브 README · 80자로 접은 글을 옮기면 벨로그는 줄바꿈 한 번을 그대로 줄바꿈으로 그린다
- 검사 `[image]` (확인할 것): 올리지 않은 로컬 그림 경로 (노션 내보내기의 `Untitled.png` 같은 상대 경로)

## [1.1.0] - 2026-12-23

벨로그 글 화면이 새 클라이언트로 바뀌면서 발행 화면이 지우는 것이 늘었다. 2026-12-23 공개 글로 다시 쟀다 (`ref/velog-renderer.md`).

### 바뀜

- 발행 화면 재현: 글쓴이가 쓴 HTML 의 `style` 을 태그를 가리지 않고 지우고, 글쓴이가 쓴 `<svg>` 를 지운다. KaTeX 가 만든 style · svg 는 남기되 `background-color` 는 지운다. `!youtube[…]` 같은 임베드는 변환하지 않는다. 태그째 지워지면 그 속성 줄은 따로 보고하지 않는다
- 검사기: `[render]` 줄에 행 번호와 대신 쓸 것을 붙인다. `[embed]` 는 한 줄에 혼자 있어도 고칠 것이다. 새 검사 `[bold]`: 발행 화면이 CommonMark 규칙이라 닫히지 않는 `**` 를 잡는다
- 조각: `hl` · `color` · `underline` · `divider` 는 대안을 알리고 멈춘다. `key` 는 인라인 코드, `progress` 는 배지 그림, `youtube` 는 썸네일 그림 링크를 낸다. 수식 글자색 `texcolor` 를 더했다
- 공개 API: `velog_api.py` 와 `doctor --online` 이 응답을 멈춘 `v2.velog.io/graphql` 대신 `v3.velog.io/graphql` 을 쓴다. v3 는 인자를 `input: {...}` 하나로 받는다. 주소는 `velog_api.API` 한 곳에 둔다
- 문서: `SKILL.md` · `ref/velog-renderer.md` · `ref/decorations.md` · README 를 실측에 맞췄다

## [1.0.0] - 2026-12-08

첫 공개판.

### 추가

- 발행 화면 재현 `scripts/render/velog-render.mjs`: 벨로그의 렌더 · 정화 설정을 같은 라이브러리 버전으로 돌려서, 미리보기에는 보이지만 발행하면 지워지는 태그 · 속성 · 스타일을 보고한다. `--self-test`, 표준 입력, `--langs`
- 검사기 `scripts/velog_lint.py`: 문체(dash · corner · profanity · italic · cliche), 공개(terms), 렌더(render · embed · lang · checkbox · http). 검사마다 이름이 있어 `--off` 나 설정으로 끈다. `--json`
- 꾸밈 조각 `scripts/snip.py`: 형광펜 · 글자색 · 밑줄 4종 · 키보드 상자 · 배지 · 스택 표 · 조회수 카운터 · 프로필 카드 · GitHub 카드 · 링크 카드 · 그림 나란히 · 그림 폭 · SVG 구분선 · 진행 막대 · 유튜브. 모든 조각이 발행 후 남는지 시험이 확인한다
- 사용자 설정 `~/.config/velog-craft/config.json` 과 `scripts/velog_craft.py` (init · project · show · doctor). 내 문체 파일, 단어 목록, 프로젝트별 목록(원고 경로로 자동 선택)을 스킬 밖에 둔다
- 단어 목록은 `.txt` 와 `.md` 의 ```` ```velog-terms ```` 블록을 읽는다. 사람이 읽는 '글에 쓰지 않는 것' 문서가 그대로 원본이 된다
- 공개 API 읽기 `scripts/velog_api.py` (series · posts · post · url)
- 썸네일 틀 4종(담백판 · 사진 + 로고 · 윈98 설치 마법사 · 윈98 오류창 잔상)과 `scripts/thumb.sh` (2400×1200, macOS · Linux 크롬 찾기)
- 문서: 렌더러 근거표, 꾸밈 조리법과 외부 서비스 상태, 문체 기본값, 사용자 문체 틀, 설정 형식, 썸네일 규칙
- 시험(`tests/`)과 GitHub Actions

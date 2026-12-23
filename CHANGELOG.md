# Changelog

이 스킬의 바뀐 점. 형식은 [Keep a Changelog](https://keepachangelog.com/ko/1.1.0/) 를 느슨하게 따른다.

## [Unreleased]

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

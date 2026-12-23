# velog-craft

벨로그(velog.io) 글을 쓰고, 꾸미고, 발행 전에 검사하고, 썸네일까지 만드는 AI 에이전트 스킬 (Claude Code · SKILL.md 를 읽는 에이전트).

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![test](https://github.com/rhino-ty/velog-craft/actions/workflows/test.yml/badge.svg)](https://github.com/rhino-ty/velog-craft/actions/workflows/test.yml)
[![English](https://img.shields.io/badge/README-English-blue)](README.md)

## 왜 만들었나

벨로그 발행 화면은 HTML 을 정화(sanitize)해서 많은 것을 지운다. **2026년 12월부터는 글쓴이가 쓴 `style` 이 전부 지워진다.** `<span style>` 형광펜 · 글자색 · 밑줄(Velog Editor Plus 가 넣는 것도 같다), 인라인 `<svg>`, `!youtube[ID]` 임베드 문법이 남지 않는다 (원문 유튜브 `<iframe>` 은 크기 지정만 지워지고 남는다). `<mark>`, `<details>`, `font-size` 는 원래 지워졌다. AI 에게 '형광펜 넣어줘'라고 하면 대개 이런 문법을 쓴다.

이 스킬은 공개 글로 잰 발행 화면을 로컬에서 재현해서, **발행 후에도 남는 문법만** 쓰고 지워질 것과 대신 쓸 것을 미리 알려 준다.

## 할 수 있는 것

| | |
|---|---|
| 꾸밈 | 단축키(인라인 코드) · 수식 색(영어 · 숫자) · 기술 배지와 스택 표 · 조회수 카운터 · 벨로그 프로필 카드 · GitHub 저장소 카드 · 링크 카드(og:image) · 그림 폭 · 그림 나란히 · 진행 배지 · 유튜브 썸네일 링크 (재생기가 필요하면 원문 iframe). 형광펜 · 글자색 · 밑줄 · SVG 구분선은 지워져서 대안을 알린다 |
| 검사 | 발행하면 지워지는 태그 · 속성 · 스타일과 대신 쓸 것 (렌더 재현이 설치되지 않았으면 그것부터 크게 알린다), 임베드 문법, 80자로 접은 문단(벨로그는 줄바꿈 한 번이 그대로 줄바꿈), 올리지 않은 로컬 그림 경로, 누구에게나 공개하면 안 되는 꼴(사설 IP · AWS 키와 계정 번호 · Slack · Discord 웹훅 · 토큰 · 개인 키 · 내부 호스트 · 메일 주소, 코드 블록 안도 본다), HTML 주석(화면엔 안 보여도 공개 API 로 원문이 읽힌다), 색이 안 입혀지는 코드 언어, 그림으로 안 그려지는 mermaid 블록, AI 티 나는 문장부호(한국어 문장의 엠대쉬 · 세미콜론, 낫표, 한글 기울임. 취향이 갈려서 기본은 확인할 것이고 설정 `lint.error` 로 고칠 것으로 올린다), 상투어, 내부 정보일 수 있는 단어 |
| 원고 | 내 문체 파일을 따라 쓰고, 꾸밈은 넣지 않고 후보를 문장과 함께 제안한다 (고른 것만 넣는다) |
| 썸네일 | 2:1 2400×1200. 담백판 · 사진 + 로고 · 윈도우 98 설치 마법사 · 윈도우 98 오류창 잔상 틀 |
| 읽기 | 공개 API 로 내 시리즈 이름 · 제목 꼴 · 글 본문 |

벨로그에 **발행은 하지 않는다.** 원고를 코드블록 하나로 건네고, 붙여 넣고 올리는 것은 글쓴이가 한다.

## 설치

### Claude Code 플러그인

```
/plugin marketplace add rhino-ty/skills
/plugin install velog-craft@rhino-ty
```

### skills CLI (SKILL.md 를 읽는 에이전트 모두)

```bash
npx skills add rhino-ty/velog-craft -g
```

### 처음 한 번

```bash
python3 scripts/velog_craft.py doctor --fix          # node 패키지 설치와 점검
python3 scripts/velog_craft.py init --user 내아이디   # 설정 만들기
```

필요한 것: Python 3.8+, Node 18+, 썸네일을 만들려면 Chrome · Chromium · Edge 중 하나.

## 내 문체와 내부 정보는 스킬 밖에

스킬은 누구에게나 같고, 사람마다 다른 것은 `~/.config/velog-craft/config.json` 이 가리키는 내 파일에 둔다. 스킬을 업데이트해도 그대로고, 내 말투나 회사 단어가 공개 저장소에 섞이지 않는다.

- `voice`: 내 문체 파일 (`templates/voice-template.md` 로 시작. 에이전트가 내 최근 글을 읽고 채워 줄 수 있다)
- `terms` · `projects[].terms`: 공개하면 안 될 수 있는 단어 목록. `.txt` 정규식 목록이나, 사람이 읽는 문서 안의 ```` ```velog-terms ```` 블록
- `projects[].match`: 원고 경로로 프로젝트를 알아보고 그 프로젝트 목록만 더한다

자세한 형식은 [`ref/profile.md`](ref/profile.md).

## 직접 쓰기

```bash
python3 scripts/snip.py key Ctrl Shift P                   # 단축키 (인라인 코드)
python3 scripts/snip.py youtube 영상ID "라벨"               # 유튜브 썸네일 링크
python3 scripts/snip.py stack next.js typescript postgresql # 스택 배지 한 줄
python3 scripts/velog_lint.py 원고.md                       # 발행 전 검사
node scripts/render/velog-render.mjs 원고.md --out 결과.html # 발행 화면 미리 보기
bash scripts/thumb.sh templates/plain-title.html 썸네일.png
```

## 근거

무엇이 남고 지워지는지는 공개 글의 원문(GraphQL)과 발행 화면 HTML 을 대조해 확인했다 ([`ref/velog-renderer.md`](ref/velog-renderer.md), 2026-12-23. 처음 판은 2026-12-08 에 벨로그 소스로 확인했다). 벨로그가 렌더러를 바꾸면 결과가 달라질 수 있다. 달라진 것을 보면 이슈로 알려 주면 좋겠다.

로컬 재현 코드는 [velog-io/velog](https://github.com/velog-io/velog) (MIT) 를 바탕으로 한다. [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)

## 만든 사람

Taeyeon Yoon ([rhino-ty](https://github.com/rhino-ty)). 다른 스킬은 [rhino-ty/skills](https://github.com/rhino-ty/skills).

## 라이선스

MIT

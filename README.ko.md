# velog-craft

벨로그(velog.io) 글을 쓰고, 꾸미고, 발행 전에 검사하고, 썸네일까지 만드는 AI 에이전트 스킬 (Claude Code · SKILL.md 를 읽는 에이전트).

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![test](https://github.com/rhino-ty/velog-craft/actions/workflows/test.yml/badge.svg)](https://github.com/rhino-ty/velog-craft/actions/workflows/test.yml)
[![English](https://img.shields.io/badge/README-English-blue)](README.md)

## 왜 만들었나

벨로그 글쓰기 화면의 **미리보기는 정화(sanitize)를 거치지 않는다.** `<mark>`, `<details>`, `font-size` 가 미리보기에서는 멀쩡하다가 발행하면 사라진다. AI 에게 '형광펜 넣어줘'라고 하면 대개 이런 문법을 쓴다.

이 스킬은 벨로그 글 화면과 같은 렌더 · 정화 설정을 로컬에서 돌려서, **발행 후에도 남는 문법만** 쓰고 지워질 것을 미리 알려 준다. Velog Editor Plus 같은 확장 프로그램 없이도 같은 꾸밈이 된다 (결과물이 같은 `<span style>` 이다).

## 할 수 있는 것

| | |
|---|---|
| 꾸밈 | 형광펜 6색 · 글자색 · 밑줄(실선 · 점선 · 이중 · 형광) · 키보드 상자 · 기술 배지와 스택 표 · 조회수 카운터 · 벨로그 프로필 카드 · GitHub 저장소 카드 · 링크 카드(og:image) · 그림 폭 · 그림 나란히 · SVG 구분선 · 진행 막대 · 유튜브 임베드 |
| 검사 | 발행하면 지워지는 태그 · 속성 · 스타일, 한 줄에 혼자 있지 않은 임베드, 색이 안 입혀지는 코드 언어, AI 티 나는 문장부호(한국어 문장의 엠대쉬 · 세미콜론, 낫표), 상투어, 내부 정보일 수 있는 단어 |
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
python3 scripts/snip.py hl "꼭 기억할 문장"                 # 노란 형광펜
python3 scripts/snip.py key Ctrl Shift P                   # 키보드 상자
python3 scripts/snip.py stack next.js typescript postgresql # 스택 배지 한 줄
python3 scripts/velog_lint.py 원고.md                       # 발행 전 검사
node scripts/render/velog-render.mjs 원고.md --out 결과.html # 발행 화면 미리 보기
bash scripts/thumb.sh templates/plain-title.html 썸네일.png
```

## 근거

무엇이 남고 지워지는지는 벨로그 소스와 실제 발행 글의 DOM 으로 확인했다 ([`ref/velog-renderer.md`](ref/velog-renderer.md), 2026-12-08). 벨로그가 렌더러를 바꾸면 결과가 달라질 수 있다. 달라진 것을 보면 이슈로 알려 주면 좋겠다.

로컬 재현 코드는 [velog-io/velog](https://github.com/velog-io/velog) (MIT) 를 바탕으로 한다. [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)

## 만든 사람

Taeyeon Yoon ([rhino-ty](https://github.com/rhino-ty)). 다른 스킬은 [rhino-ty/skills](https://github.com/rhino-ty/skills).

## 라이선스

MIT

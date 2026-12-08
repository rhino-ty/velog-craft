# 벨로그 렌더러: 발행하면 무엇이 남는가

꾸밈을 고르기 전에 이 표부터 본다. 근거는 추측이 아니라 소스와 실제 글이다.

## 근거

| 무엇 | 어디 | 확인한 날 |
|---|---|---|
| 글 보기 · 글쓰기 화면 렌더러 | `github.com/velopert/velog-client` `src/components/common/MarkdownRender.tsx` (커밋 `23d73f6`, 2026-04-26) | 2026-12-08 |
| 글자 꾸밈 허용 스타일 | 같은 저장소 `src/lib/katexWhitelist.ts` | 2026-12-08 |
| 본문 CSS | 같은 저장소 `src/components/common/Typography.tsx` | 2026-12-08 |
| 실제 발행 글 대조 | `velog.io/@0verfl0w767/Velog-Editor-Plus-…` 의 DOM: `span style` 의 color · background-color 가 남고, `img` 에 `alt` 가 남는다 | 2026-12-08 |

`github.com/velog-io/velog`(Next.js) 에도 같은 이름의 렌더러가 있지만 **프로필 소개(About)에만 쓰인다.** 그쪽은 `img` 에 `src` 만 허용해서 결과가 다르다. 글 화면은 styled-components 를 쓰는 예전 클라이언트다 (`__NEXT_DATA__` 없음, `sc-` 클래스 165개).

**로컬 재현(`scripts/render/velog-render.mjs`)은 MIT 라이선스인 `velog-io/velog` 의 렌더 코드를 바탕으로 하고, 실제 글 화면과 다른 두 곳만 바꿨다**: `img` 허용 속성(`src` → `src alt width height`)과 코드 언어 `dart` · `docker`. 두 렌더러의 나머지 로직은 같다. `velopert/velog-client` 에는 라이선스 파일이 없어서 그 코드는 옮기지 않고, 무엇이 남는지 확인하는 근거로만 썼다.

Velog가 렌더러를 바꾸면 `scripts/render/velog-render.mjs` 를 다시 맞춘다. 실제 글에서 남는 것이 이 표와 다르면 그게 신호다.

---

## 가장 큰 함정: 미리보기 ≠ 발행 화면

글쓰기 화면 오른쪽 미리보기는 `filter()`(sanitize-html)를 **거치지 않는다.** 그래서 `<details>`, `<mark>`, `font-size` 같은 것이 미리보기에서는 멀쩡히 보이고 발행하면 사라진다.

확인은 미리보기가 아니라 `node scripts/render/velog-render.mjs 원고.md` 로 한다. 지워지는 것을 줄 단위로 알려 준다.

---

## 파이프라인

`remark-breaks` → `remark-parse` → `remark-slug` → `prismPlugin` → `embedPlugin` → `remark-rehype` → `rehype-raw` → `remark-math` → `rehype-katex` → `rehype-stringify` → `filter()`

- **줄바꿈 한 번이 그대로 줄바꿈이다** (`remark-breaks`). 문단을 나누려면 빈 줄
- **제목에 id 가 붙는다** (`remark-slug`). `[목차](#제목-그대로)` 로 글 안 링크가 된다. 오른쪽 목차는 h1~h3 로 자동 생성
- **수식** `$…$` · `$$…$$` 은 KaTeX

---

## 남는 태그와 속성

| 태그 | 남는 속성 | 메모 |
|---|---|---|
| `span` | `style` (아래 22개 속성만) | 글자 꾸밈은 전부 이것 하나로 한다 |
| `img` | `src` `alt` `width` `height` | 크기 조절은 `width="60%"` |
| `a` | `href` `name` `target` | `target="_blank"` 는 남고 `rel` 은 지워진다 |
| `iframe` | `src` `allow` `allowfullscreen` `scrolling` `class` | 주소가 `www.youtube.com` · `codesandbox.io` · `codepen.io` 일 때만. 그 밖은 빈 상자가 된다 |
| `svg` · `path` · `line` | **모든 속성** | KaTeX 때문에 열려 있다. 인라인 그림을 그릴 수 있다 |
| `input` | `type` 만 | 체크리스트의 `checked` 가 지워진다 → `[x]` 도 빈 칸으로 보인다 |
| `ol` | `start` | 번호를 이어 갈 수 있다 |
| 전부 | `class` `id` `aria-hidden` | |
| 그 밖에 남는 태그 | `h1~h6 blockquote p ul ol li b i strong em strike del code pre hr br div table thead tbody tr th td caption` 와 MathML 태그 | `div` 는 남지만 `style` · `align` 은 지워진다 |

## `span style` 에서 남는 22개 속성

`color` · `background-color` · `border-width` · `border-style` · `border-color` · `border-top-width` · `border-bottom-width` · `border-right-width` · `border-right-style` · `margin` · `margin-left` · `margin-right` · `margin-top` · `padding-left` · `width` · `min-width` · `height` · `position` · `top` · `left` · `bottom` · `vertical-align`

(`text-align` 도 남지만 span 은 줄 안 요소라 효과가 없다)

**지워지는 것**: `font-size` · `font-weight` · `text-decoration` · `display` · `padding`(왼쪽만 남음) · `border-bottom`(축약형) · `background`(축약형) · `border-radius` · `box-shadow`

밑줄은 그래서 `border-bottom` 이 아니라 `border-width: 0 0 2.5px 0; border-style: solid; border-color: …` 로 쓴다.

---

## 지워지는 태그 (미리보기에서는 보인다)

| 지워지는 것 | 대신 |
|---|---|
| `<details>` `<summary>` (접기) | 없다. 길면 글을 나눈다 |
| `<mark>` | `span` 형광펜 (`snip.py hl`) |
| `<u>` | `span` 밑줄 (`snip.py underline`) |
| `<kbd>` | 테두리 `span` 안에 인라인 코드 (`snip.py key`) |
| `<sub>` `<sup>` | 수식 `$H_2O$` · `$x^2$` |
| `<p style>` `<div align>` 표의 `:---:` 정렬 | 가운데 정렬은 할 수 없다. 그림은 원래 가운데 |
| SVG 의 `rect` `circle` `text` `g` | `path` 로 그린다 (`M0 0H10V10H0Z` 가 사각형) |
| gist · 트위터 외 iframe | 그림 링크 카드 (`snip.py linkcard`) |

---

## 그림이 놓이는 방식 (Typography.tsx)

- 문단 안의 그림은 `display: block; margin: 3rem auto` → **한 줄에 하나, 가운데, 위아래 여백 큼**
- 그래서 배지 여러 개를 한 줄에 써도 **세로로 쌓인다.** 한 줄로 보이려면 표 한 줄에 넣는다 (`snip.py stack`, `snip.py side`)
- 표 안 그림은 위아래 1.5rem. 표에는 테두리와 줄무늬 배경이 있다

---

## 임베드

| 문법 | 결과 |
|---|---|
| `!youtube[영상ID]` | 유튜브 플레이어. `!youtube[영상ID?start=90]` 이면 90초부터 |
| `!codesandbox[샌드박스ID]` | CodeSandbox |
| `!codepen[사용자/embed/펜ID]` | CodePen (`codepen.io/` 뒤 경로를 그대로) |
| `!twitter[사용자/status/글ID]` | 트윗 (트위터 스크립트를 불러온다) |

**한 줄에 그것만 둔다.** 앞뒤에 글자가 붙으면 변환되지 않고 글자로 남는다 (`embedPlugin` 이 문단의 첫 글자 노드가 정확히 `!youtube` 인지 본다).

---

## 코드 블록 언어

색이 입혀지는 언어: `bash sh shell javascript js typescript ts jsx tsx css scss html xml svg python py go java c cpp csharp cs graphql php aspnet sql swift kotlin kt erlang elixir ruby rb rust yaml yml dart docker dockerfile`

**`json` · `diff` · `http` · `toml` · `ini` 는 없다.** 써도 되지만 색 없이 나온다 (markup 으로 처리). 최신 목록은 `node scripts/render/velog-render.mjs --langs`.

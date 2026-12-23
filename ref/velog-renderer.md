# 벨로그 렌더러: 발행하면 무엇이 남는가

꾸밈을 고르기 전에 이 표부터 본다. 근거는 추측이 아니라 실제 공개 글이다.

## 근거 (2026-12-23 다시 잼)

2026년 12월에 velog.io 의 글 화면이 새 클라이언트로 바뀌었다. 본문은 서버가 만든 HTML 이 그대로 들어오고, 정화(sanitize) 설정은 클라이언트 코드에 없어서 소스로는 알 수 없다. 그래서 공개 글의 **원문**과 **화면**을 대조해서 쟀다.

- 원문: `https://v3.velog.io/graphql` 의 `post(input: {username, url_slug}) { body }`
- 화면: 글 주소의 HTML 에서 본문 상자(`velog-typography`) 안만 잘라 태그 · 속성을 센다. 몇 편은 헤드리스 크롬으로 스크립트 실행 뒤의 DOM 도 봤고 결과가 같았다
- 표본은 `searchPosts` 로 찾고, 원문의 코드 블록 · 인라인 코드 안에 있는 것은 셈에서 뺐다

2026-12-08 에는 `@0verfl0w767` 의 Velog Editor Plus 소개 글 DOM 에서 `span style` 의 color · background-color 가 남는 것을 봤다. 12월 23일에 그 작성자의 Editor Plus 소개 글(`Velog-글쓰기를-더-강력하게`, 11월 30일 발행)을 다시 보면 형광펜 · 글자색 · 밑줄 10곳이 모두 속성 없는 `<span>` 이다. 12-08 기록의 주소는 이와 달라서 같은 글인지는 확인하지 못했다. **12월 이전에 발행한 글도 지금 규칙으로 그려진다.** 바뀐 정확한 날짜는 모른다. Velog Editor Plus 1.0.3(12-22)은 새 편집기에서 도구 모음이 다시 뜨게 고친 것이고, 발행 화면에서 색이 지워지는 것과는 상관없다.

벨로그가 또 바꾸면 이 표와 `scripts/render/velog-render.mjs` 를 다시 맞춘다. 실제 글에서 남는 것이 이 표와 다르면 그게 신호다.

### 잰 표 (2026-12-23 기록)

| 원문에 쓴 것 | 발행 화면 | 표본 (공개 글) |
|---|---|---|
| `<span style="color · background-color · border-…">` | **style 이 지워진다.** 속성 없는 `<span>` 만 남는다 | `@0verfl0w767` Editor Plus 소개 글 (형광펜 · 글자색 · 밑줄 10곳 전부) |
| `<p style>` · `<img style>` · 표 정렬 | style · align 이 지워진다 | `@0verfl0w767`, `@seungsang00`, `@oneuleun` |
| `class` (div · p · span) | 남는다 | `@0verfl0w767`, `@bangina`, `@cheongyeon` |
| 원문 `<svg>` · `<path>` | **통째로 지워진다** (감싼 div 는 빈 채로 남는다) | `@bangina` SVG 애니메이션 글 (2개) |
| 수식 `$…$` `$$…$$` (KaTeX) | 그려진다. KaTeX 가 만든 span 의 style(height · margin · top · vertical-align · width · border-…)과 루트 기호 같은 svg 도 남는다 | `@zinu`, `@jeong0982`, `@nonlunch`, `@kdoubleh22`, `@silver0` |
| `$\color{#2EB6FF}{…}$` | 글자색이 남는다 (hex 만. `tomato` 같은 이름 색은 안 남는다) | `@sharlotte_04` |
| `$\colorbox{#fff5b1}{…}$` | **배경색이 지워진다** (상자만 남는다) | `@thomaslee330`, `@sharlotte_04` |
| `!youtube[ID]` (혼자 있는 줄) | **변환되지 않는다.** `<p>!youtube[ID]</p>` 글자로 보인다 | `@dongyi` (DOM 도 확인), `@sharlotte_04` |
| `!twitter[…]` | 글자로 보인다 | `@sharlotte_04` |
| `!codepen[…]` · `!codesandbox[…]` | 확인 못 함 (표본 없음). 같은 문법이라 같다고 본다 | |
| 허용 밖 주소의 `<iframe>` | `src` 가 지워진 빈 상자 | `@superlipbalm`, `@oneuleun` |
| 원문 `<iframe src="https://www.youtube.com/embed/…">` | **남는다.** `src` `title` `frameborder` `allow` `allowfullscreen` 이 남고 `width` · `height` 만 지워진다. 재생기로 그려진다 (폭 1024 화면에서 768×430, 폭 400 화면에서 368×430. 높이가 그대로라 폰에서는 위아래가 빈다) | `@zoepark` (스크립트 실행 뒤 DOM 까지 확인), `@otter275` (11개) |
| 원문 codepen · codesandbox `<iframe>` | 확인 못 함 (표본 없음). 로컬 재현은 허용 주소로 둔다 | |
| `<img>` 의 `src` `alt` `width` `height` | 남는다 (`loading` · `decoding` 이 붙는다) | `@kangciu`, `@thomaslee330`, `@myungwoo` |
| 링크로 감싼 그림 `[![](그림)](주소)` | 남는다 | `@making-a-scene`, `@surim014` |
| `<a target="_blank">` | 남는다. `rel` 은 없다 | `@dmb04109`, `@soo5289` |
| 체크리스트 `- [x]` | `<input type="checkbox">` 만, 체크가 지워진다 | `@yuuuye`, `@kyy806` |
| `<details>` `<mark>` `<kbd>` `<u>` `<sup>` `<sub>` `<font>` `<center>` | 태그가 지워진다 (글자는 남는다) | 각 2편 |
| `ol` 의 `start` | 남는다 | `@ubin_ing` |
| 닫는 `**` 앞이 문장부호이고 뒤에 글자가 붙은 굵게 (`**[링크](주소)**에`, `**<span>…</span>**도`) | **굵게가 안 되고 `**` 가 글자로 보인다** (CommonMark 규칙). 로컬 재현의 옛 해석기는 굵게로 그려서 못 잡는다. 검사기 `[bold]` 가 잡는다 | `@0verfl0w767` (3곳. 화면 strong 9개, 옛 해석기 12개) |
| 본문에 `#` (h1) 이 있을 때 | 제목이 한 단계씩 내려간다 (h1 → h2, h2 → h3) | `@0verfl0w767`, `@kdoubleh22` |
| ```` ```mermaid ```` 코드 블록 | **그림으로 그려지지 않는다.** `<pre><code class="language-mermaid">` 그대로 코드 글자로 보인다. 본문에 svg 가 없고 mermaid 스크립트도 불러오지 않는다 (flowchart · sequence · class · state · ER · gantt · mindmap · gitGraph · timeline) | `@byeongjunmin00` (4개), `@wumonga` (10개), `@alphanewbie` (5개). 모두 끝까지 내린 뒤 스크립트 실행 뒤 DOM 으로 확인 |
| 코드 블록 색 | Prism 꼴 `token` 클래스가 보인다. 언어 목록은 다시 재지 않았다 | |

### 로컬 재현 (`scripts/render/velog-render.mjs`)

MIT 라이선스인 `velog-io/velog` 의 렌더 코드를 바탕으로 하고, 위 실측에 맞춰 바꿨다.

- **글쓴이가 쓴 HTML 에 정화가 먼저 걸린다**: rehype-raw 다음, KaTeX 전에 모든 `style` 과 `svg` 를 지운다. 그래서 KaTeX 가 만든 style · svg 는 남고 글쓴이 것만 지워진다 (실측과 같은 결과)
- KaTeX span 스타일 목록에서 `background-color` 를 뺐다 (`\colorbox`)
- 발행 쪽 렌더에서 임베드 플러그인을 뺐다 (`!youtube` 는 글자로 남는다)
- `img` 허용 속성은 `src alt width height`

`velopert/velog-client`(옛 글 화면)에는 라이선스 파일이 없어서 그 코드는 옮기지 않았다.

---

## 미리보기와 발행 화면

옛 글쓰기 화면의 미리보기는 정화를 거치지 않아서, 미리보기에는 보이는데 발행하면 지워지는 것이 많았다. **새 편집기(CodeMirror 6)의 미리보기가 어떤지는 확인하지 못했다** (로그인해야 볼 수 있다). 어느 쪽이든 판단은 미리보기가 아니라 `node scripts/render/velog-render.mjs 원고.md` 로 한다. 발행 화면에서 지워지는 것을 알려 준다.

---

## 파이프라인 (로컬 재현의 것)

벨로그 서버가 실제로 무엇을 쓰는지는 모른다. 아래는 `velog-render.mjs` 의 순서다.

`remark-breaks` → `remark-parse` → `remark-slug` → `prismPlugin` → `remark-rehype` → `rehype-raw` → (글쓴이 HTML 정화) → `remark-math` → `rehype-katex` → `rehype-stringify` → `filter()`

- **줄바꿈 한 번이 그대로 줄바꿈이다** (`remark-breaks`). 문단을 나누려면 빈 줄. 깃허브 README 나 80자로 접은 글을 옮기면 문장 중간에서 줄이 끊겨 보인다 (검사 `[wrap]`)
- **HTML 주석 `<!-- -->` 은 화면에 안 보이지만 원문에 남는다.** 공개 API(`post.body`)로 누구나 원문을 읽으니 메모를 주석으로 숨기지 않는다 (검사 `[comment]`)
- **제목에 id 가 붙는다**. `[목차](#제목-그대로)` 로 글 안 링크가 된다. 오른쪽 목차는 h1~h3 로 자동 생성
- **수식** `$…$` · `$$…$$` 은 KaTeX

---

## 남는 것 한눈에

| 태그 | 남는 속성 | 메모 |
|---|---|---|
| `img` | `src` `alt` `width` `height` | 크기 조절은 `width="60%"` |
| `a` | `href` `target` | 그림을 감싸도 남는다 (링크 카드) |
| `iframe` (유튜브) | `src` `title` `frameborder` `allow` `allowfullscreen` | `width` · `height` 는 지워지고 768×430 으로 그려진다 (좁은 화면에서는 폭만 준다) |
| 전부 | `class` `id` | **`style` 은 어느 태그든 지워진다** |
| `ol` | `start` | 번호를 이어 갈 수 있다 |
| `input` | `type` 만 | 체크리스트 `[x]` 도 빈 칸으로 보인다 |
| 그 밖에 남는 태그 | `h1~h6 blockquote p ul ol li strong em del code pre hr br div table thead tbody tr th td` 와 KaTeX 가 만드는 태그 | 마크다운이 만드는 것은 실측으로 남는다. `b` `i` `strike` 처럼 HTML 로 직접 쓰는 태그는 옛 소스 기준이고 다시 재지 않았다 |

**글자를 눈에 띄게 하는 방법은 이제 마크다운 문법뿐이다**: 굵게 `**`, 인용 `>`, 제목 `##`, 인라인 코드, 취소선 `~~`. 영어 · 숫자에 색이 꼭 필요하면 수식 `$\color{#fa5252}{\text{…}}$` (한글은 본문과 다른 글꼴로 나온다).

---

## 지워지는 것과 대신 쓸 것

| 지워지는 것 | 대신 |
|---|---|
| `span` 형광펜 · 글자색 · 밑줄, `<mark>` `<u>` | 결론 · 숫자는 **굵게**, 경고는 `>` 인용 한 줄, 영어 · 숫자 색은 수식 (`snip.py texcolor`) |
| `<kbd>`, 테두리 `span` 키보드 상자 | 인라인 코드 `` `Ctrl` + `V` `` (`snip.py key`) |
| `<svg>` 구분선 · 진행 막대 | `---`, 진행은 배지 그림 (`snip.py progress`), 그 밖은 PNG |
| `!youtube[ID]` | 썸네일 그림을 영상 주소로 링크 (`snip.py youtube`). 재생기가 필요하면 원문 `<iframe src="https://www.youtube.com/embed/ID">` (남는다, 크기 지정만 지워진다) |
| `!twitter` · `!codepen` · `!codesandbox`, 허용 밖 주소의 iframe | 링크 카드 (`snip.py linkcard`) 또는 그냥 링크 |
| `$\colorbox{…}$` | **굵게** |
| `<details>` `<summary>` (접기) | 없다. 길면 글을 나눈다 |
| `<sub>` `<sup>` | 수식 `$H_2O$` · `$x^2$` |
| `<p style>` `<div align>` 표의 `:---:` 정렬 | 가운데 정렬은 할 수 없다. 그림은 원래 가운데 |
| `font-size` | 제목(`##`) |

---

## 그림이 놓이는 방식 (본문 CSS, 2026-12-23 새 화면에서 확인)

- 문단 안의 그림은 `display: block; margin: 3rem auto` → **한 줄에 하나, 가운데, 위아래 여백 큼**
- 그래서 배지 여러 개를 한 줄에 써도 **세로로 쌓인다.** 한 줄로 보이려면 표 한 줄에 넣는다 (`snip.py stack`, `snip.py side`)
- 표 안 그림은 위아래 1.5rem. 표에는 테두리와 머리줄 굵은 선이 있다

---

## 코드 블록 언어

옛 글 화면 기준으로 색이 입혀지던 언어: `bash sh shell javascript js typescript ts jsx tsx css scss html xml svg python py go java c cpp csharp cs graphql php aspnet sql swift kotlin kt erlang elixir ruby rb rust yaml yml dart docker dockerfile`

**`json` · `diff` · `http` · `toml` · `ini` 는 없었다.** 새 화면에서는 다시 재지 않았다. 최신 목록은 `node scripts/render/velog-render.mjs --langs`.

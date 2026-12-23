# 꾸밈 조리법

모든 조각은 `scripts/snip.py` 가 만든다. 손으로 쓸 때도 아래 모양을 그대로 쓴다. 발행 후 남는지의 근거는 `ref/velog-renderer.md` (이 스킬이 2026-12-23 에 잰 기록).

> **2026년 12월부터 발행 화면이 글쓴이가 쓴 `style` 을 전부 지운다.** `<span style>` 로 하던 형광펜 · 글자색 · 밑줄 · 키보드 상자와 인라인 SVG 구분선 · 진행 막대는 이제 남지 않는다. `snip.py hl · color · underline · divider` 는 대안을 알리고 멈춘다. Velog Editor Plus 같은 확장 프로그램으로 넣어도 결과는 같다 (같은 `span` 이다).

## 언제 꾸미나

**꾸밈은 원고에 기본으로 넣지 않는다.** 후보를 문장과 함께 제안하고 사용자가 고른 것만 넣는다 (SKILL.md 4단계).

꾸밈은 **읽는 사람이 놓치면 안 되는 곳**에만 쓴다. 담담한 과정 글이라면 한 글에 굵게 · 인용 강조는 합쳐서 서너 곳이면 충분하다. 다 칠하면 아무것도 안 보인다.

| 쓰임 | 고를 것 |
|---|---|
| 글의 결론 한 줄, 숫자 하나 | **굵게** (`**`). 더 세게 보이려면 그 문장을 `>` 인용 한 줄로 뺀다 |
| 문장 속 핵심어 | **굵게** |
| 경고 · 틀린 것 · 하면 안 되는 것 | `> ⚠️ …` 인용 한 줄, 또는 ~~취소선~~ 으로 틀린 것을 긋고 옳은 것을 옆에 |
| 단축키 · 버튼 | 인라인 코드 (`key`): `` `Ctrl` + `V` `` |
| 영어 · 숫자에 색이 꼭 필요할 때 | 수식 색 (`texcolor`). 한글에는 쓰지 않는다 |
| 쓴 기술 | 스택 배지 표 (`stack`). 글 맨 위나 '어떻게 만들었나' 절에 한 번 |
| 다른 글 · 저장소 소개 | 링크 카드 (`linkcard`, `ghcard`) |
| 절 나누기 | `---` |
| 진행 상황 · 비율 | 진행 배지 그림 (`progress`) |
| 화면 둘 비교 | 그림 나란히 (`side`) |
| 영상 | 썸네일 링크 (`youtube`) |

---

## 글자

마크다운 문법만 남는다.

```markdown
**결론 한 줄**
> **배포는 3분 만에 끝났다.**
> ⚠️ 이 옵션을 켜면 기존 설정이 지워진다
~~틀렸던 값~~ 맞는 값
`Ctrl` + `V`
```

**굵게가 깨지는 꼴**: 닫는 `**` 앞이 `)` `>` 같은 문장부호이고 바로 뒤에 글자가 붙으면 `**` 가 글자로 보인다. 링크는 안쪽을 굵게 한다.

```markdown
**[GitHub 이슈](https://…)**에 남겨 주세요     ← 깨진다
[**GitHub 이슈**](https://…)에 남겨 주세요     ← 된다
```

**글자 크기는 못 바꾼다.** 크게 보이려면 제목(`##`)을 쓴다.

### 수식으로 칠한 글자 (영어 · 숫자만)

```markdown
$\color{#fa5252}{\text{Error}}$
```

KaTeX 가 만든 글자색(hex)은 남는다. 이름 색(`tomato`)은 지워지니 hex 로 쓴다. **한글은 KaTeX 글꼴이 아니라 다른 글꼴로 나와 본문과 어긋난다.** `$\colorbox{…}$` 형광펜은 배경이 지워져서 안 된다.

| 이름 | hex |
|---|---|
| 빨강 | `#fa5252` |
| 주황 | `#fd7e14` |
| 민트(벨로그) | `#12b886` |
| 파랑 | `#228be6` |
| 보라 | `#7950f2` |
| 회색 | `#868e96` |

### 지워지는 것 (참고)

```html
<span style="background-color: #fff3bf; color: #212529;">형광펜</span>   → 발행하면 <span>형광펜</span>
<span style="color: #fa5252;">빨간 글자</span>                           → <span>빨간 글자</span>
<span style="border-width: 0 0 2.5px 0; border-style: solid;">밑줄</span>  → <span>밑줄</span>
<mark> <u> <kbd>                                                         → 태그째 지워진다
```

---

## 배지 · 카운터 · 카드 (전부 그림)

그림은 어디서 오든 `src` 가 남는다. 다만 **본문 그림은 한 줄에 하나씩 가운데 놓인다.** 여러 개를 한 줄로 보이려면 표 한 줄에 넣는다.

| 무엇 | 서비스 | 상태 (2026-12-23) | 메모 |
|---|---|---|---|
| 기술 배지 | `img.shields.io/badge/이름-색?style=flat-square&logo=슬러그` | 200 | 로고 슬러그는 simpleicons.org |
| 조회수 | `hits.sh/velog.io/@아이디/슬러그.svg` | 200 | 그림을 불러올 때마다 1 오른다 (내 방문, 미리보기도 센다). 서비스가 방문자 IP 를 본다 |
| 조회수 (대안) | `api.visitorbadge.io/api/visitors?path=…` · `visitor-badge.laobi.icu/badge?page_id=…` | 200 | visitorbadge 는 브라우저가 아닌 요청(User-Agent 없음)에 403 을 준다. 글 화면에서는 보인다 |
| 벨로그 프로필 카드 | `velo-card.profilecard.workers.dev/api?name=아이디&layout=compact` | 200 | 0verfl0w767 이 만든 것. `layout=thumbnail` 은 최근 글 썸네일까지 |
| GitHub 저장소 카드 | `opengraph.githubassets.com/1/owner/repo` | 200 | GitHub 이 만드는 공유 그림. 별 · 포크 수가 들어간다 |
| GitHub 통계 카드 | `github-readme-stats.vercel.app` | 200 | 12-08 에는 503 · 402 로 막혀 있었다. 공용 인스턴스는 사용량이 넘치면 또 막힌다. 오래 둘 글이면 직접 Vercel 에 띄운다 |
| 옛 조회수 | `hits.seeyoufarm.com` | 응답 없음 | 서비스 종료 |

카운터는 글 성격과 맞을 때만 단다. 벨로그가 이미 글쓴이에게 조회수를 보여 주니, 독자에게 보여 줄 이유가 있을 때(시리즈 표지, 이벤트 글)만 쓴다.

---

## 링크 카드

벨로그에는 링크 미리보기 카드가 없다. 그 페이지의 공유 그림(og:image)을 링크로 감싸면 카드처럼 보인다.

```markdown
[![페이지 제목](https://example.com/og-image.png)](https://example.com)
```

`snip.py linkcard 주소` 가 og:image 와 제목을 읽어서 만들어 준다. 글 끝에 내 서비스 · 이전 글을 소개할 때 잘 맞는다.

---

## 그림 크기 · 나란히

```html
<img src="https://i.imgur.com/….png" width="60%">
```

```markdown
| ![](왼쪽.png) | ![](오른쪽.png) |
|---|---|
```

표에는 테두리와 머리줄 굵은 선이 보인다. 비교 화면처럼 '나란히'가 뜻이 있을 때만 쓴다.

---

## 인라인 SVG (지워진다)

글쓴이가 쓴 `<svg>` 는 발행하면 통째로 지워진다 (감싼 div 만 빈 채로 남는다). 수식(KaTeX)이 그리는 svg 만 남는다.

- 절 나누기는 `---`
- 진행 막대는 배지 그림: `snip.py progress 70` → `![진행 70%](https://img.shields.io/badge/…)`
- 그림이 필요하면 PNG 로 만들어 올린다

---

## 도식 (mermaid 는 그려지지 않는다)

```` ```mermaid ```` 블록은 깃허브 · 노션과 달리 발행 화면에서 **코드 글자로 보인다** (`ref/velog-renderer.md`). 도식을 보이려면 그림 파일로 넣는다.

1. [mermaid.live](https://mermaid.live) 에 코드를 붙여 넣고 PNG 로 내보낸다. 사내 구조처럼 밖에 붙이면 안 되는 도식이면 내 컴퓨터에서 `npx -p @mermaid-js/mermaid-cli mmdc -i 도식.mmd -o 도식.png -s 2`
2. 벨로그 편집기에 PNG 를 끌어 놓고, 나온 주소에 도식 내용을 적은 대체 글자를 단다: `![주문 요청이 결제 서버를 거쳐 돌아오는 순서](주소)`
3. 원본 코드는 원고 옆에 `.mmd` 로 남겨 둔다. 고칠 때 다시 뽑는다

mermaid 문법을 설명하는 글이라 코드를 보이는 것이 목적이면 그대로 둔다.

---

## 영상 · 임베드

`!youtube[ID]` 같은 임베드 문법은 **발행 화면에서 변환되지 않고 글자로 남는다** (한 줄에 혼자 있어도). 유튜브는 썸네일 그림을 영상 주소로 링크하는 것을 먼저 권한다. 어디서나 같은 그림 한 장으로 보인다.

```markdown
[![YouTube 영상](https://img.youtube.com/vi/영상ID/hqdefault.jpg)](https://www.youtube.com/watch?v=영상ID&t=90s)
```

`snip.py youtube 영상ID "라벨" --start 90` 이 만들어 준다.

글 안에서 바로 재생되어야 하면 유튜브의 '공유 → 퍼가기' 코드를 그대로 붙인다. 원문 `<iframe src="https://www.youtube.com/embed/영상ID">` 은 재생기로 남는다. `width` · `height` 는 지워지고 768×430 으로 그려진다 (폭 1024 화면에서 잼. 좁은 화면에서는 폭만 줄고 높이 430 이라 위아래가 빈다).

```html
<iframe src="https://www.youtube.com/embed/영상ID" title="YouTube video player" allowfullscreen></iframe>
```

트위터 · CodePen · CodeSandbox · gist 는 임베드 문법이 글자로 남으니 링크 카드나 링크로 둔다 (원문 codepen · codesandbox iframe 은 재 보지 않았다). 코드는 코드 블록으로 붙인다.

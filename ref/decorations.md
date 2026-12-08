# 꾸밈 조리법

모든 조각은 `scripts/snip.py` 가 만든다. 손으로 쓸 때도 아래 모양을 그대로 쓴다. 발행 후 남는지는 `ref/velog-renderer.md` 에서 확인했다.

## 언제 꾸미나

**꾸밈은 원고에 기본으로 넣지 않는다.** 후보를 문장과 함께 제안하고 사용자가 고른 것만 넣는다 (SKILL.md 4단계).

꾸밈은 **읽는 사람이 놓치면 안 되는 곳**에만 쓴다. 담담한 과정 글이라면 한 글에 형광펜 · 색 글자는 합쳐서 서너 곳이면 충분하다. 다 칠하면 아무것도 안 보인다.

| 쓰임 | 고를 것 |
|---|---|
| 글의 결론 한 줄, 숫자 하나 | 형광펜 (`hl`). 굵게(`**`)보다 한 단계 위 |
| 문장 속 핵심어 | 밑줄 (`underline`). 형광펜보다 가볍다 |
| 경고 · 틀린 것 | 빨간 글자 (`color --tone red`) |
| 단축키 · 버튼 | 키보드 상자 (`key`) |
| 쓴 기술 | 스택 배지 표 (`stack`). 글 맨 위나 '어떻게 만들었나' 절에 한 번 |
| 다른 글 · 저장소 소개 | 링크 카드 (`linkcard`, `ghcard`) |
| 절 나누기 | 보통은 `---`. 시리즈 표지 같은 곳에만 SVG 구분선 (`divider`) |
| 진행 상황 · 비율 | 진행 막대 (`progress`) |
| 화면 둘 비교 | 그림 나란히 (`side`) |

---

## 글자

```html
<span style="background-color: #fff3bf; color: #212529;">노란 형광펜</span>
<span style="color: #fa5252;">빨간 글자</span>
<span style="border-width: 0 0 2.5px 0; border-style: solid; border-color: #12b886;">밑줄</span>
<span style="border-width: 0 0 4px 0; border-style: double; border-color: #12b886;">이중 밑줄</span>
<span style="border-width: 0 0 5px 0; border-style: solid; border-color: #ffd43b;">형광 밑줄</span>
```

| 이름 | 글자색 | 형광펜(배경 / 글자) |
|---|---|---|
| 빨강 | `#fa5252` | |
| 주황 | `#fd7e14` | |
| 민트(벨로그) | `#12b886` | `#c3fae8` / `#087f5b` |
| 파랑 | `#228be6` | `#d0ebff` / `#1864ab` |
| 보라 | `#7950f2` | `#e5dbff` / `#5f3dc4` |
| 회색 | `#868e96` | `#f1f3f5` / `#495057` |
| 노랑 | | `#fff3bf` / `#212529` |
| 핑크 | | `#ffdeeb` / `#a61e4d` |

Velog Editor Plus 프리셋과 같은 값이다 (open-color). 확장 프로그램 없이 붙여 넣어도 같은 결과가 나온다.

**굵게와 겹칠 때** 강조 깨짐을 피하려고 `**` 를 span 바깥에 둔다: `**<span style="…">문구</span>**`

**글자 크기는 못 바꾼다** (`font-size` 가 지워진다). 크게 보이려면 제목(`##`)을 쓴다.

---

## 키보드 상자

```html
<span style="background-color: #f1f3f5; color: #212529; border-width: 1px 1px 2px 1px; border-style: solid; border-color: #adb5bd;">`Alt`</span> + <span style="…같은 스타일…">`V`</span>
```

`<kbd>` 는 지워져서 테두리 span 으로 감싼 인라인 코드로 만든다.

---

## 배지 · 카운터 · 카드 (전부 그림)

그림은 어디서 오든 `src` 가 남는다. 다만 **본문 그림은 한 줄에 하나씩 가운데 놓인다.** 여러 개를 한 줄로 보이려면 표 한 줄에 넣는다.

| 무엇 | 서비스 | 2026-12-08 상태 | 메모 |
|---|---|---|---|
| 기술 배지 | `img.shields.io/badge/이름-색?style=flat-square&logo=슬러그` | 200 | 로고 슬러그는 simpleicons.org |
| 조회수 | `hits.sh/velog.io/@아이디/슬러그.svg` | 200 | 그림을 불러올 때마다 1 오른다 (내 방문, 미리보기도 센다). 서비스가 방문자 IP 를 본다 |
| 조회수 (대안) | `api.visitorbadge.io/api/visitors?path=…` · `visitor-badge.laobi.icu/badge?page_id=…` | 200 | |
| 벨로그 프로필 카드 | `velo-card.profilecard.workers.dev/api?name=아이디&layout=compact` | 200 | 0verfl0w767 이 만든 것. `layout=thumbnail` 은 최근 글 썸네일까지 |
| GitHub 저장소 카드 | `opengraph.githubassets.com/1/owner/repo` | 200 | GitHub 이 만드는 공유 그림. 별 · 포크 수가 들어간다 |
| GitHub 통계 카드 | `github-readme-stats.vercel.app` | **503 · 402** | 공용 인스턴스가 막혔다. 쓰려면 직접 Vercel 에 띄운다 |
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

## 인라인 SVG (구분선 · 진행 막대)

벨로그는 KaTeX 때문에 `svg` · `path` · `line` 을 속성째 남긴다. `rect` · `circle` · `text` 는 지워진다.

```html
<svg width="100%" height="12" viewBox="0 0 600 12" preserveAspectRatio="none" fill="none" stroke="#12b886"><line x1="0" y1="6" x2="600" y2="6" stroke-width="2" stroke-dasharray="10 6"/></svg>
```

- 사각형은 `path d="M0 0H600V14H0Z"`
- 글자를 SVG 안에 넣을 수 없다. 설명은 SVG 아래 줄에 쓴다
- 복잡한 그림은 SVG 로 그리지 말고 PNG 로 만들어 imgur 에 올린다

---

## 임베드

```markdown
!youtube[영상ID?start=90]
```

한 줄에 그것만 둔다. 유튜브 · CodeSandbox · CodePen · 트위터만 된다. gist 는 안 되니 코드 블록으로 붙인다.

---

## 수식으로 하는 꾸밈 (마지막 수단)

`$\textcolor{#12b886}{\text{글자}}$` · `$\colorbox{#fff3bf}{글자}$` 도 남는다. 다만 한글이 KaTeX 글꼴이 아니라 다른 글꼴로 나와 본문과 어긋난다. 영어 · 숫자 · 수식에만 쓴다. 아래첨자 · 위첨자(`H_2O`, `x^2`)는 이게 유일한 방법이다.

#!/usr/bin/env python3
"""벨로그 본문에 붙여 넣을 꾸밈 조각을 만든다.

여기서 만드는 것은 전부 '발행해도 남는' 문법만 쓴다 (ref/velog-renderer.md, 2026-12-23 에 잰 기록).
- 2026-12 부터 발행 화면은 글쓴이가 쓴 HTML 의 style 을 전부 지운다. 그래서 <span style> 로 하던
  형광펜 · 글자색 · 밑줄 · 키보드 상자는 만들지 않는다. hl · color · underline · divider 는 대안을 알리고 멈춘다
- 그림(배지 · 카운터 · 카드 · 썸네일)은 <img src> 라서 어디서 오든 남는다. 링크로 감싼 그림도 남는다
- 글쓴이가 쓴 <svg> 는 통째로 지워진다. 수식(KaTeX)이 만드는 색과 그림은 남는다

색 이름은 Velog Editor Plus 프리셋(open-color)과 같다.

--user 를 주지 않으면 설정 파일의 username 을 쓴다 (scripts/vc_config.py).

쓰는 법 (출력은 표준 출력, 그대로 복사해 붙인다):
  snip.py key Ctrl Shift P               (단축키: 인라인 코드를 + 로 잇는다)
  snip.py texcolor "Error" [--tone red|orange|mint|blue|purple|gray | --hex #123456]
                                         (수식으로 칠한 글자. 영어 · 숫자만. 한글은 본문과 다른 글꼴로 나온다)
  snip.py badge 이름 [--hex 000000] [--logo nextdotjs] [--logo-color white]
  snip.py stack next.js nestjs postgresql typescript   (기술 스택 배지. 표 한 줄로 나온다)
  snip.py counter velog-글-슬러그 [--user 아이디] [--label 조회]
  snip.py ghcard owner/repo              (GitHub 저장소 카드 그림 + 링크)
  snip.py velocard [compact|thumbnail] [--user 아이디] [--width 500]   (벨로그 프로필 카드)
  snip.py linkcard https://주소          (그 페이지의 og:image 로 링크 카드)
  snip.py side 그림1 그림2 [그림3]        (그림 나란히: 표 한 줄)
  snip.py img 주소 --width 60%           (그림 폭 조절)
  snip.py progress 70 [--hex #12b886] [--label 진행]   (진행 배지 그림)
  snip.py youtube 영상ID ["라벨"] [--start 초]   (썸네일 그림을 영상 주소로 링크. 라벨은 --label 로도 준다)

  만들지 않는 것 (발행하면 지워진다): hl · color · underline · divider
"""
import argparse
import html
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vc_config as C  # noqa: E402

FG = {'red': '#fa5252', 'orange': '#fd7e14', 'mint': '#12b886', 'blue': '#228be6',
      'purple': '#7950f2', 'gray': '#868e96', 'green': '#40c057'}

# 발행하면 지워지는 꾸밈 → 대신 쓸 것 (ref/decorations.md)
GONE = {
    'hl': '형광펜(span background-color)은 발행하면 지워진다. 결론 한 줄 · 숫자는 **굵게**, '
          '더 세게 보이려면 > 인용 한 줄로 뺀다',
    'color': '글자색(span color)은 발행하면 지워진다. 경고 · 틀린 것은 **굵게** 나 > ⚠️ 인용으로 쓴다. '
             '영어 · 숫자에 색이 꼭 필요하면 snip.py texcolor',
    'underline': '밑줄(span border)은 발행하면 지워진다. 핵심어는 **굵게** 로 쓴다',
    'divider': 'SVG 구분선은 발행하면 통째로 지워진다. 절 나누기는 --- 로 쓴다',
}

# 자주 쓰는 스택. 이름 → (표시 이름, 배경 hex, simple-icons 슬러그, 글자색)
STACK = {
    'next.js': ('Next.js', '000000', 'nextdotjs', 'white'),
    'react': ('React', '61DAFB', 'react', 'black'),
    'typescript': ('TypeScript', '3178C6', 'typescript', 'white'),
    'javascript': ('JavaScript', 'F7DF1E', 'javascript', 'black'),
    'nestjs': ('NestJS', 'E0234E', 'nestjs', 'white'),
    'node.js': ('Node.js', '5FA04E', 'nodedotjs', 'white'),
    'postgresql': ('PostgreSQL', '4169E1', 'postgresql', 'white'),
    'drizzle': ('Drizzle', 'C5F74F', 'drizzle', 'black'),
    'tailwindcss': ('Tailwind_CSS', '06B6D4', 'tailwindcss', 'white'),
    'pnpm': ('pnpm', 'F69220', 'pnpm', 'white'),
    'aws': ('AWS', '232F3E', 'amazonwebservices', 'white'),
    'docker': ('Docker', '2496ED', 'docker', 'white'),
    'python': ('Python', '3776AB', 'python', 'white'),
    'godot': ('Godot', '478CBF', 'godotengine', 'white'),
    'vercel': ('Vercel', '000000', 'vercel', 'white'),
    'claude': ('Claude', 'D97757', 'claude', 'white'),
}


def shields(label, hexcolor, logo=None, logo_color='white'):
    q = {'style': 'flat-square'}
    if logo:
        q['logo'] = logo
        q['logoColor'] = logo_color
    lab = label.replace('-', '--').replace(' ', '_')
    url = f'https://img.shields.io/badge/{urllib.parse.quote(lab)}-{hexcolor}?{urllib.parse.urlencode(q)}'
    return f'![{label.replace("_", " ")}]({url})'


def og_meta(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (velog-craft link card)'})
    page = urllib.request.urlopen(req, timeout=15).read(600_000).decode('utf-8', 'replace')

    def meta(prop):
        for pat in (rf'<meta[^>]+(?:property|name)=["\']{prop}["\'][^>]+content=["\']([^"\']+)',
                    rf'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\']{prop}["\']'):
            m = re.search(pat, page, re.I)
            if m:
                return html.unescape(m.group(1))
        return None
    title = meta('og:title') or (re.search(r'<title>([^<]+)', page) or [None, url])[1]
    image = meta('og:image')
    if image and image.startswith('/'):
        image = urllib.parse.urljoin(url, image)
    return title.strip(), image


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('kind')
    ap.add_argument('args', nargs='*')
    ap.add_argument('--tone')
    ap.add_argument('--hex')
    ap.add_argument('--logo')
    ap.add_argument('--logo-color', default='white')
    ap.add_argument('--user')
    ap.add_argument('--label')
    ap.add_argument('--width')
    ap.add_argument('--start', type=int)
    a = ap.parse_args()
    k, xs = a.kind, a.args

    if k in GONE:
        sys.exit(f'{k}: {GONE[k]}')
    if k == 'key':
        # <kbd> 도, 테두리 span 도 발행하면 지워진다. 인라인 코드는 회색 상자로 남는다
        out = ' + '.join(f'`{x}`' for x in xs)
    elif k == 'texcolor':
        # KaTeX 가 만든 span 의 color(#hex)는 남는다. 이름 색(tomato)은 지워지니 hex 로만 쓴다
        col = a.hex or FG[a.tone or 'red']
        text = xs[0].replace('\\', '').replace('{', '').replace('}', '').replace('$', '')
        if re.search(r'[가-힣]', text):
            print('한글은 KaTeX 글꼴이 아니라 다른 글꼴로 나와 본문과 어긋난다. **굵게** 를 권한다', file=sys.stderr)
        out = f'$\\color{{{col}}}{{\\text{{{text}}}}}$'
    elif k == 'badge':
        out = shields(xs[0], (a.hex or '12b886').lstrip('#'), a.logo, a.logo_color)
    elif k == 'stack':
        parts = []
        for x in xs:
            key = x.lower()
            if key not in STACK:
                sys.exit(f'모르는 스택: {x}. snip.py badge 이름 --hex 색 --logo 슬러그 로 직접 만든다 '
                         f'(슬러그는 simpleicons.org)')
            name, hx, logo, lc = STACK[key]
            parts.append(shields(name, hx, logo, lc))
        # 벨로그는 본문 그림을 전부 display:block 으로 그린다. 한 줄에 쓰면 세로로 쌓이니 표 한 줄에 넣는다
        out = f'| {" | ".join(parts)} |\n|{"---|" * len(parts)}'
    elif k == 'counter':
        # hits.sh: 그림을 불러올 때마다 1 오른다. 미리보기 · 내 방문도 센다. 서비스가 보는 것은 방문자 IP 뿐
        slug = xs[0]
        target = f'velog.io/@{C.username(a.user)}/{urllib.parse.quote(slug)}'
        q = {'label': a.label or '조회', 'color': (a.hex or '12b886').lstrip('#'), 'labelColor': '495057'}
        out = f'![조회수](https://hits.sh/{target}.svg?{urllib.parse.urlencode(q)})'
    elif k == 'velocard':
        # velo-card (0verfl0w767 이 만든 벨로그 프로필 카드, Cloudflare Workers). layout: compact | thumbnail
        user = C.username(a.user)
        q = {'name': user, 'layout': xs[0] if xs else 'compact', 'theme': 'notion', 'width': a.width or '500'}
        out = (f'[![velog](https://velo-card.profilecard.workers.dev/api?{urllib.parse.urlencode(q)})]'
               f'(https://velog.io/@{user})')
    elif k == 'ghcard':
        repo = xs[0]
        out = f'[![{repo}](https://opengraph.githubassets.com/1/{repo})](https://github.com/{repo})'
    elif k == 'linkcard':
        title, image = og_meta(xs[0])
        if not image:
            sys.exit(f'og:image 가 없다. 링크만 쓴다: [{title}]({xs[0]})')
        out = f'[![{title}]({image})]({xs[0]})'
    elif k == 'side':
        cells = ' | '.join(f'![]({x})' for x in xs)
        out = f'| {cells} |\n|{"---|" * len(xs)}'
    elif k == 'img':
        out = f'<img src="{xs[0]}" width="{a.width or "60%"}">'
    elif k == 'progress':
        pct = max(0, min(100, float(xs[0])))
        label = a.label or '진행'
        q = urllib.parse.quote
        url = (f'https://img.shields.io/badge/{q(label.replace("-", "--"))}-{q(f"{pct:g}%")}-'
               f'{(a.hex or "12b886").lstrip("#")}?style=flat-square')
        out = f'![{label} {pct:g}%]({url})'
    elif k == 'youtube':
        # !youtube[ID] 는 발행 화면에서 글자로 남는다. 썸네일 그림(img.youtube.com)을 영상 주소로 링크한다.
        # 원문 <iframe src="https://www.youtube.com/embed/ID"> 도 남지만 크기 지정이 지워진다 (ref/decorations.md)
        vid = xs[0]
        label = a.label or (' '.join(xs[1:]) if len(xs) > 1 else 'YouTube 영상')
        watch = f'https://www.youtube.com/watch?v={vid}' + (f'&t={a.start}s' if a.start else '')
        out = f'[![{label}](https://img.youtube.com/vi/{vid}/hqdefault.jpg)]({watch})'
    else:
        sys.exit(f'모르는 종류: {k}')
    print(out)


if __name__ == '__main__':
    main()

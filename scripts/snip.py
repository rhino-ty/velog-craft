#!/usr/bin/env python3
"""벨로그 본문에 붙여 넣을 꾸밈 조각을 만든다.

여기서 만드는 것은 전부 '발행해도 남는' 문법만 쓴다 (ref/velog-renderer.md).
- 글자 꾸밈은 <span style> 하나로 한다. 벨로그는 span 에만 style 을 남기고,
  남기는 속성은 color · background-color · border-* · margin · padding-left · width 등 22개뿐이다.
- 그림 위의 그림(배지 · 카운터 · 카드)은 <img src> 라서 어디서 오든 남는다.
- 구분선 · 진행 막대는 인라인 SVG 의 <path> · <line> 으로 그린다. rect · circle · text 는 지워진다.

색 이름은 Velog Editor Plus 프리셋(open-color)과 같다.

--user 를 주지 않으면 설정 파일의 username 을 쓴다 (scripts/vc_config.py).

쓰는 법 (출력은 표준 출력, 그대로 복사해 붙인다):
  snip.py hl "문장" [--tone yellow|mint|pink|blue|purple|gray]
  snip.py color "문장" [--tone red|orange|mint|blue|purple|gray | --hex #123456]
  snip.py underline "문장" [--style solid|dashed|double|marker] [--hex #12b886]
  snip.py key Ctrl Shift P               (키보드 상자)
  snip.py badge 이름 [--hex 000000] [--logo nextdotjs] [--logo-color white]
  snip.py stack next.js nestjs postgresql typescript   (기술 스택 배지. 표 한 줄로 나온다)
  snip.py counter velog-글-슬러그 [--user 아이디] [--label 조회]
  snip.py ghcard owner/repo              (GitHub 저장소 카드 그림 + 링크)
  snip.py velocard [compact|thumbnail] [--user 아이디] [--width 500]   (벨로그 프로필 카드)
  snip.py linkcard https://주소          (그 페이지의 og:image 로 링크 카드)
  snip.py side 그림1 그림2 [그림3]        (그림 나란히: 표 한 줄)
  snip.py img 주소 --width 60%           (그림 폭 조절)
  snip.py divider [--style line|dashed|dots|wave] [--hex #12b886]
  snip.py progress 70 [--hex #12b886] [--label "진행 70%"]
  snip.py youtube 영상ID [--start 초]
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
BG = {'yellow': ('#fff3bf', '#212529'), 'mint': ('#c3fae8', '#087f5b'), 'pink': ('#ffdeeb', '#a61e4d'),
      'blue': ('#d0ebff', '#1864ab'), 'purple': ('#e5dbff', '#5f3dc4'), 'gray': ('#f1f3f5', '#495057')}
UNDERLINE = {'solid': ('2.5px', 'solid'), 'dashed': ('2px', 'dashed'), 'double': ('4px', 'double'),
             'marker': ('5px', 'solid')}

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


def span(text, style):
    return f'<span style="{style}">{text}</span>'


def shields(label, hexcolor, logo=None, logo_color='white'):
    q = {'style': 'flat-square'}
    if logo:
        q['logo'] = logo
        q['logoColor'] = logo_color
    lab = label.replace('-', '--').replace(' ', '_')
    url = f'https://img.shields.io/badge/{urllib.parse.quote(lab)}-{hexcolor}?{urllib.parse.urlencode(q)}'
    return f'![{label.replace("_", " ")}]({url})'


def svg_line(inner, height=12, hexcolor='#12b886'):
    # 폭은 본문 폭(100%)에 맞추고 세로는 고정. preserveAspectRatio=none 이라 가로로만 늘어난다
    return (f'<svg width="100%" height="{height}" viewBox="0 0 600 {height}" preserveAspectRatio="none" '
            f'fill="none" stroke="{hexcolor}">{inner}</svg>')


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
    ap.add_argument('--style')
    ap.add_argument('--logo')
    ap.add_argument('--logo-color', default='white')
    ap.add_argument('--user')
    ap.add_argument('--label')
    ap.add_argument('--width')
    ap.add_argument('--start', type=int)
    a = ap.parse_args()
    k, xs = a.kind, a.args

    if k == 'hl':
        bg, fg = BG[a.tone or 'yellow']
        out = span(xs[0], f'background-color: {a.hex or bg}; color: {fg};')
    elif k == 'color':
        out = span(xs[0], f'color: {a.hex or FG[a.tone or "red"]};')
    elif k == 'underline':
        w, st = UNDERLINE[a.style or 'solid']
        col = a.hex or ('#ffd43b' if a.style == 'marker' else '#12b886')
        out = span(xs[0], f'border-width: 0 0 {w} 0; border-style: {st}; border-color: {col};')
    elif k == 'key':
        # Editor Plus 의 단축키 상자와 같은 모양. <kbd> 는 지워져서 span 테두리 + 인라인 코드로 만든다
        box = ('background-color: #f1f3f5; color: #212529; border-width: 1px 1px 2px 1px; '
               'border-style: solid; border-color: #adb5bd;')
        out = ' + '.join(span(f'`{x}`', box) for x in xs)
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
    elif k == 'divider':
        col = a.hex or '#12b886'
        st = a.style or 'dashed'
        if st == 'line':
            inner = '<line x1="0" y1="6" x2="600" y2="6" stroke-width="2"/>'
        elif st == 'dashed':
            inner = '<line x1="0" y1="6" x2="600" y2="6" stroke-width="2" stroke-dasharray="10 6"/>'
        elif st == 'dots':
            inner = '<line x1="0" y1="6" x2="600" y2="6" stroke-width="4" stroke-linecap="round" stroke-dasharray="0 14"/>'
        else:  # wave
            d = 'M0 6 ' + ' '.join(f'Q{x + 7.5} {0 if (x // 15) % 2 == 0 else 12} {x + 15} 6' for x in range(0, 600, 15))
            inner = f'<path d="{d}" stroke-width="2"/>'
        out = svg_line(inner, 12, col)
    elif k == 'progress':
        pct = max(0, min(100, float(xs[0])))
        col = a.hex or '#12b886'
        w = 6 * pct
        bar = (f'<svg width="100%" height="14" viewBox="0 0 600 14" preserveAspectRatio="none">'
               f'<path d="M0 0H600V14H0Z" fill="#e9ecef"/><path d="M0 0H{w:g}V14H0Z" fill="{col}"/></svg>')
        out = bar + (f'\n{a.label}' if a.label else '')
    elif k == 'youtube':
        code = xs[0] + (f'?start={a.start}' if a.start else '')
        out = f'\n!youtube[{code}]\n'
    else:
        sys.exit(f'모르는 종류: {k}')
    print(out)


if __name__ == '__main__':
    main()

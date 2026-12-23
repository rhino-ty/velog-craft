#!/usr/bin/env python3
"""벨로그에 붙여 넣기 전에 원고를 점검한다.

세 갈래를 본다. 줄마다 [검사 이름] 이 붙고, 이름으로 끌 수 있다 (--off 또는 설정의 lint.off).

  문체 (AI 티 · 공개 글 예절). dash · corner · italic 은 취향이 갈려서 확인할 것이다.
  내 글에서는 꼭 고친다면 설정 "lint": {"error": ["dash", "corner", "italic"]} 로 올린다
    dash       한국어 문장의 엠대쉬 · 엔대쉬 · 세미콜론 · `--`            확인할 것
    corner     낫표 「」 『』                                             확인할 것
    profanity  욕                                                         고칠 것
    italic     본문 한글 기울임 (그림 바로 아래 캡션 줄은 괜찮다)          확인할 것
    cliche     '알아보겠습니다' 같은 상투어                                확인할 것
  공개
    terms      단어 목록에 걸린 단어 (내부 정보일 수 있는 것)              확인할 것
               목록은 설정의 terms · 원고 경로로 고른 프로젝트의 terms · --terms 파일.
               코드 블록 · 인라인 코드 · 태그 · 주석 안도 본다
    leak       누구에게나 위험한 꼴: 사설 IP · AWS 키 · 계정 번호 · 웹훅 · 토큰 · 개인 키 ·
               internal · corp 호스트 · 메일 주소. 코드 블록 안도 본다     확인할 것
    comment    HTML 주석 <!-- -->: 화면에는 안 보여도 원문이 공개 API 로 읽힌다  확인할 것
  렌더 (벨로그 발행 화면 재현, scripts/render/velog-render.mjs)
    render     발행 화면에서 지워지는 태그 · 속성 · 스타일 (대안을 같이 알린다)  고칠 것
               2026-12 부터 글쓴이가 쓴 style 은 전부 지워진다: 형광펜 · 글자색 · 밑줄 · 키보드 상자 span 포함
               렌더 재현을 못 돌리면 그것이 고칠 것 맨 위에 나온다 (doctor --fix)
    embed      !youtube[…] 같은 임베드 문법 (발행 화면에서 변환되지 않고 글자로 남는다)  고칠 것
               원문 <iframe src="https://www.youtube.com/embed/…"> 은 재생기로 남는다      참고
    bold       닫히지 않는 ** (발행 화면은 CommonMark 규칙이라 '**[링크](주소)**에' 처럼
               닫는 ** 앞이 문장부호이고 뒤에 글자가 붙으면 ** 가 글자로 보인다)          고칠 것
    lang       벨로그가 색을 입히지 않는 코드 언어, 그림으로 안 그려지는 mermaid  확인할 것
    checkbox   체크된 체크리스트 (발행하면 체크가 지워진다)                 확인할 것
    http       http 그림 · 링크                                            확인할 것
    image      올리지 않은 그림 경로 (노션 내보내기의 Untitled.png 같은 상대 경로)  확인할 것
    wrap       문단 중간의 줄바꿈 (벨로그는 줄바꿈 한 번이 그대로 줄바꿈)   확인할 것

쓰는 법:
  velog_lint.py 원고.md                     원고 전체가 본문
  velog_lint.py 원고.md --body              ```markdown 코드블록 안, 또는 ===== 줄 다음부터를 본문으로 본다
  velog_lint.py - < 원고.md                 표준 입력
  velog_lint.py 원고.md --project 이름      설정의 그 프로젝트 단어 목록을 더한다 (원고 경로로도 자동으로 고른다)
  velog_lint.py 원고.md --terms 목록.txt    단어 목록을 더한다 (여러 번 줄 수 있다, .md 면 ```velog-terms 블록)
  velog_lint.py 원고.md --off dash,italic   검사 끄기
  velog_lint.py 원고.md --error dash,corner 그 검사를 고칠 것으로 올린다 (설정의 lint.error 와 같다)
  velog_lint.py 원고.md --warn bold         그 검사를 확인할 것으로 내린다 (설정의 lint.warn 과 같다. 렌더 실패는 안 내려간다)
  velog_lint.py 원고.md --json              결과를 JSON 으로
끝 상태: 고칠 것이 있으면 1, 확인할 것뿐이거나 없으면 0, 사용법 · 설정 오류는 2.
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vc_config as C  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RENDER = ROOT / 'scripts' / 'render' / 'velog-render.mjs'

HANGUL = re.compile(r'[가-힣]')
PROFANITY = re.compile(r'ㅈㄴ|ㅅㅂ|ㅆㅂ|ㅂㅅ|씨발|시발(?!점)|씨바|존나|졸라|좆|병신|개새|ㅄ')
CLICHE = re.compile(r'살펴보겠습니다|알아보겠습니다|이 글에서는|오늘은 .{1,20}에 대해|결론적으로|다양한 방법|중요한 역할')
IMG_LINE = re.compile(r'^\s*(!\[[^\]]*\]\([^)]*\)|<img\b|\[!\[)')
EMBED = re.compile(r'!(youtube|twitter|codesandbox|codepen)\[')
# 지워지는 것 → 대신 쓸 것. 실측 근거는 ref/velog-renderer.md
HINTS = [
    (r'^<span style="(background-color|color|border)', '글자 꾸밈 span 은 발행하면 style 이 지워진다. '
     '결론 · 숫자는 **굵게**, 경고는 > 인용, 단축키는 인라인 코드. 영어 · 숫자 색만 필요하면 snip.py texcolor'),
    (r'^<span style=', 'span 의 style 은 발행하면 지워진다. 굵게 · 인용 · 제목(##)으로 바꾼다'),
    (r'^<(mark|u)>', '**굵게** 로 바꾼다'),
    (r'^<kbd>', '인라인 코드로 쓴다: `Ctrl` + `V` (snip.py key)'),
    (r'^<(svg|path|line|rect|circle|text|g|polyline|polygon)[> ]', 'SVG 는 통째로 지워진다. 구분선은 ---, 그림은 PNG 로 올린다'),
    (r'^<(sup|sub)>', '수식으로 쓴다: $H_2O$ · $x^2$'),
    (r'^<(details|summary)>', '접기는 없다. 길면 글을 나눈다'),
    (r'^<iframe', 'iframe 은 허용 밖 주소면 빈 상자가 된다. 유튜브는 www.youtube.com/embed 주소면 남는다. '
     '그 밖은 snip.py linkcard'),
    (r'^<aside>', '> 인용으로 쓴다'),
    (r'^<font>', '**굵게** 로 쓴다. 영어 · 숫자 색만 필요하면 snip.py texcolor'),
    (r'^<center>', '가운데 정렬은 할 수 없다. 그림은 원래 가운데 놓인다'),
    (r'^<img style', '그림 크기는 width 속성으로 (snip.py img)'),
    (r'^<\w+ align>', '정렬(표의 :---: 포함)은 지워진다. 가운데 정렬은 할 수 없고 그림은 원래 가운데 놓인다'),
    (r'^<\w+ style=', '정렬 · 크기 style 은 지워진다. 그림은 원래 가운데, 글자 크기는 제목(##)으로'),
]


def lines_with(md, what):
    # '<span style="color:…">' → span 의 style 에 color 가 있는 행 (background-color 는 따로),
    # '<img width>' → img 에 width 가 있는 행, '<svg>' → <svg 가 있는 행 (코드 블록 밖)
    m = re.match(r'<([\w-]+)(?:[ ]([\w-]+)(?:="([\w-]+):)?)?', what)
    if not m:
        return ''
    tag, attr, prop = m.group(1), m.group(2), m.group(3)
    if prop:
        tail = rf'[^>]*\b{attr}\s*=\s*["\'][^"\']*(?<![\w-]){re.escape(prop)}\s*:'
    else:
        tail = rf'[^>]*\b{attr}\s*=' if attr else ''
    pat = re.compile(rf'<{tag}\b' + tail, re.I)
    hits, fence = [], False
    for i, raw in enumerate(md.split('\n'), 1):
        if raw.strip().startswith('```'):
            fence = not fence
            continue
        if not fence and pat.search(re.sub(r'`[^`]*`', '', raw)):
            hits.append(f'{i}행')
    return ' · '.join(hits[:5]) + (' 외' if len(hits) > 5 else '')


def lines_with_text(md, pattern):
    hits, fence = [], False
    for i, raw in enumerate(md.split('\n'), 1):
        if raw.strip().startswith('```'):
            fence = not fence
            continue
        if not fence and re.search(pattern, raw):
            hits.append(f'{i}행')
    return ' · '.join(hits[:5])


def hint_for(what):
    for pat, hint in HINTS:
        if re.search(pat, what):
            return hint
    return ''
RULES = ['dash', 'corner', 'profanity', 'italic', 'cliche', 'terms', 'leak', 'comment', 'render', 'embed', 'bold',
         'lang', 'checkbox', 'http', 'image', 'wrap']

YOUTUBE_IFRAME = re.compile(r'<iframe\b[^>]*\bsrc\s*=\s*["\']https://www\.youtube\.com/embed/', re.I)

# 누구에게나 위험한 꼴 (사용자 단어 목록과 따로). 코드 블록 안도 본다: 설정 · 로그를 붙인 곳에 많다
LEAK = [
    ('사설 IP', re.compile(r'(?<![\w.])(?:10(?:\.\d{1,3}){3}|172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2}|192\.168(?:\.\d{1,3}){2})(?![\w.]*\d)')),
    ('AWS 액세스 키', re.compile(r'\b(?:AKIA|ASIA)[0-9A-Z]{16}\b')),
    ('AWS 계정 번호', re.compile(r'arn:aws[\w-]*:[\w-]*:[\w-]*:\d{12}\b|(?i:aws|account|계정)\D{0,30}(?<!\d)\d{4}-?\d{4}-?\d{4}(?!\d)')),
    ('Slack 웹훅 · 토큰', re.compile(r'hooks\.slack\.com/(?:services|workflows|triggers)/\S+|\bxox[abprs]-[\w-]{10,}')),
    ('Discord 웹훅', re.compile(r'discord(?:app)?\.com/api/webhooks/\d+')),
    ('GitHub 토큰', re.compile(r'\bgh[pousr]_[A-Za-z0-9]{36}\b|\bgithub_pat_\w{22,}')),
    ('API 키', re.compile(r'\bsk-(?:ant-|proj-|live_)?[A-Za-z0-9_-]{20,}')),
    ('개인 키', re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----')),
]
INTERNAL_LABELS = {'internal', 'corp', 'intra', 'intranet', 'lan'}
CODE_EXT = {'ts', 'tsx', 'js', 'jsx', 'mjs', 'py', 'go', 'java', 'kt', 'rb', 'rs', 'md', 'json', 'yaml', 'yml', 'css',
            'html', 'sh', 'txt'}  # internal.ts 같은 파일 이름은 호스트가 아니다
REVERSE_DOMAIN = {'com', 'org', 'net', 'io', 'kr', 'jp', 'de', 'dev', 'jdk', 'java', 'javax', 'android'}  # com.x.internal.Foo 같은 패키지 이름
HOST = re.compile(r'(?<![\w@.-])(?:[a-z0-9-]+\.)+[a-z0-9-]+(?![\w-])', re.I)
EMAIL = re.compile(r'(?<![\w.+-])([\w.+-]+)@([\w-]+(?:\.[\w-]+)*\.[a-z]{2,})\b', re.I)
SENT_END = re.compile(r'([.!?。…:;)\]」』"\'~>]|[다요죠네음함임됨])$')


def _kind(ch):
    if ch is None or ch.isspace():
        return 'space'
    return 'punct' if unicodedata.category(ch)[0] in 'PS' else 'word'


def broken_bold(line):
    # CommonMark 의 왼쪽 · 오른쪽 flanking 규칙으로 ** 짝을 맞춰 보고, 짝이 안 맞는 ** 의 위치를 돌려준다.
    # 발행 화면(2026-12 새 화면)이 이 규칙을 따른다: '**[GitHub 이슈](주소)**에' 의 ** 가 글자로 남았다
    runs = [m.start() for m in re.finditer(r'(?<!\*)\*\*(?!\*)', line)]
    opened, bad = [], []
    for i in runs:
        p = _kind(line[i - 1] if i > 0 else None)
        n = _kind(line[i + 2] if i + 2 < len(line) else None)
        can_open = n != 'space' and (n != 'punct' or p in ('space', 'punct'))
        can_close = p != 'space' and (p != 'punct' or n in ('space', 'punct'))
        if can_close and opened:
            opened.pop()
        elif can_open:
            opened.append(i)
        else:
            bad.append(i)
    return bad + opened


def strip_code(line):
    # 인라인 코드와 HTML 태그(style 속성의 ; 포함)는 문장이 아니라서 뺀다
    return re.sub(r'<[^>]+>', '', re.sub(r'`[^`]*`', '', line))


def body_of(text, only_block):
    if not only_block:
        return text
    m = re.search(r'^(`{3,})markdown\n(.*?)\n\1\s*$', text, re.S | re.M)
    if m:
        return m.group(2)
    m = re.search(r'^={5,}\s*$\n(.*)', text, re.S | re.M)
    if m:
        return m.group(1)
    print('--body: ```markdown 코드블록도 ===== 줄도 못 찾았다', file=sys.stderr)
    sys.exit(2)


class Report:
    def __init__(self, off, levels=None):
        self.off = off
        self.levels = levels or {}  # 검사 이름 → 'error' | 'warn' (설정 · --error · --warn)
        self.items = {'error': [], 'warn': [], 'info': []}

    def add(self, level, rule, msg, line=None, text='', first=False):
        if rule in self.off:
            return
        if level in ('error', 'warn'):
            level = self.levels.get(rule, level)
        item = {'rule': rule, 'line': line, 'msg': msg, 'text': text.strip()[:80]}
        if first:
            self.items[level].insert(0, item)
        else:
            self.items[level].append(item)


def lint_terms(md, rep, terms):
    # 원문이 통째로 공개되니 코드 블록 · 인라인 코드 · 태그 · 주석 안도 본다.
    # 태그를 뺀 글도 같이 보는 까닭: '<b>월</b> 매출' 은 화면에서 이어져 보인다
    for i, raw in enumerate(md.split('\n'), 1):
        for pat, src in terms:
            if re.search(pat, raw) or re.search(pat, strip_code(raw)):
                rep.add('warn', 'terms', f'내부 정보일 수 있음 ({src}: {pat}). 공개해도 되는 값인지 확인', i, raw)


def lint_leaks(md, rep):
    # 코드 블록 · 인라인 코드 안도 본다. 한 줄에 같은 종류는 한 번
    for i, raw in enumerate(md.split('\n'), 1):
        found = []
        for name, pat in LEAK:
            m = pat.search(raw)
            if m and 'EXAMPLE' not in m.group(0):
                found.append((name, m.group(0)))
        for m in HOST.finditer(raw):
            host = m.group(0).lower()
            labels = set(host.split('.'))
            if (labels & INTERNAL_LABELS and not host.endswith('docker.internal')
                    and host.rsplit('.', 1)[-1] not in CODE_EXT and host.split('.', 1)[0] not in REVERSE_DOMAIN):
                found.append(('내부 호스트', m.group(0)))
                break
        for m in EMAIL.finditer(raw):
            local, domain = m.group(1).lower(), m.group(2).lower()
            if local == 'git' or re.match(r'(.+\.)?example\.(com|org|net)$', domain) or domain.endswith('noreply.github.com'):
                continue
            found.append(('메일 주소', m.group(0)))
            break
        for name, val in found:
            rep.add('warn', 'leak', f'{name}일 수 있는 값 ({val[:40]}). 공개 글이다. 실제 값이면 지우거나 가린다', i, raw)


def lint_comments(md, rep):
    # HTML 주석은 화면에 안 보여도 원문(공개 API 의 post.body)에 그대로 있다. 코드 블록 · 인라인 코드 안은 뺀다
    fence, open_at = False, None
    for i, raw in enumerate(md.split('\n'), 1):
        if raw.strip().startswith('```'):
            fence = not fence
            continue
        if fence:
            continue
        line = re.sub(r'`[^`]*`', '', raw)
        pos = 0
        while True:
            if open_at is None:
                j = line.find('<!--', pos)
                if j < 0:
                    break
                open_at, pos = i, j + 4
                rep.add('warn', 'comment', 'HTML 주석: 발행 화면에는 안 보이지만 원문 마크다운은 공개 API '
                        '(v3.velog.io/graphql 의 post.body)로 누구나 읽는다. 메모 · 내부 정보면 지운다', i, raw)
            else:
                j = line.find('-->', pos)
                if j < 0:
                    break
                open_at, pos = None, j + 3


def _prose(raw):
    # 문단 글줄이면 (인용 깊이, 목록 기호를 뗀 글, 목록 기호로 시작하나) 를, 아니면 None
    m = re.match(r'^((?:\s{0,3}>)*)\s*(.*)$', raw)
    depth, text = m.group(1).count('>'), m.group(2)
    if not text.strip():
        return None
    if re.match(r'(#{1,6}\s|\||<|\$\$|```|[-*_=]{3,}\s*$|!\[|\[!\[)', text):
        return None
    item = re.match(r'([-*+]|\d+[.)])\s+(?:\[[ xX]\]\s+)?', text)
    return depth, (text[item.end():] if item else text), bool(item)


def lint_wrap(md, rep):
    # 깃허브 README · 에디터에서 80자로 접은 문단: 벨로그는 줄바꿈 한 번을 그대로 줄바꿈으로 그린다 (remark-breaks)
    lines = md.split('\n')
    fence, prev, breaks, start = False, None, [], None

    def flush():
        if breaks:
            rep.add('warn', 'wrap', f'문단 중간에서 줄이 바뀐다 ({" · ".join(f"{b}행" for b in breaks[:6])} 끝'
                    + (' 외' if len(breaks) > 6 else '') + '). 벨로그는 줄바꿈 한 번을 그대로 줄바꿈으로 그린다 '
                    '(깃허브 README 와 다르다). 한 문장은 한 줄로 잇는다. 일부러 바꾼 줄이면 그대로 둔다', start, lines[start - 1])

    for i, raw in enumerate(lines, 1):
        if raw.strip().startswith('```'):
            fence = not fence
        cur = None if fence or raw.strip().startswith('```') else _prose(raw)
        if cur is None:
            flush()
            prev, breaks, start = None, [], None
            continue
        if prev is not None and cur[0] == prev[0] and not cur[2]:
            p_raw, p_text = lines[i - 2], prev[1].rstrip()
            explicit = p_raw.endswith('  ') or p_raw.endswith('\\') or p_raw.rstrip().endswith('<br>')
            if not explicit and len(p_text) >= 30 and not SENT_END.search(p_text):
                if not breaks:
                    start = i - 1
                breaks.append(i - 1)
        prev = cur
    flush()


def lint_lines(md, rep):
    in_fence = False
    fence_langs = []
    prev_is_img = False
    for i, raw in enumerate(md.split('\n'), 1):
        if raw.strip().startswith('```'):
            if not in_fence:
                lang = raw.strip().lstrip('`').strip()
                if lang.lower().split()[:1] == ['mermaid']:
                    rep.add('warn', 'lang', 'mermaid 는 발행 화면에서 그림으로 그려지지 않고 코드 글자로 보인다 (이 스킬이 2026-12-23 에 공개 글로 잰 기록). '
                            '도식을 보이려면 mermaid.live 나 mmdc 로 PNG 를 만들어 올린다. 문법을 보여 주는 글이면 그대로 둔다', i, raw)
                else:
                    fence_langs.append((i, lang))
            in_fence = not in_fence
            prev_is_img = False
            continue
        if in_fence:
            continue
        line = strip_code(raw)
        if HANGUL.search(line):
            plain = re.sub(r'&\w+;', '', line)
            for ch, name in (('—', '엠대쉬'), ('–', '엔대쉬'), (';', '세미콜론')):
                if ch in plain:
                    rep.add('warn', 'dash', f'{name}: 마침표로 끊거나 콜론 · 괄호 · 접속부사로 바꾼다', i, raw)
            if re.search(r'[가-힣]\s?--\s?[가-힣]|[가-힣] -- ', line):
                rep.add('warn', 'dash', '`--`: 엠대쉬와 같다', i, raw)
        if re.search(r'[「」『』]', line):
            rep.add('warn', 'corner', "낫표: 작은따옴표 ' ' 로 바꾼다", i, raw)
        if PROFANITY.search(line):
            rep.add('error', 'profanity', '욕: 담담한 표현이나 가벼운 속어로 바꾼다', i, raw)
        if re.search(r'(?<![*\w])\*(?!\*)[^*\n]*[가-힣][^*\n]*(?<!\*)\*(?!\*)', line) and not prev_is_img:
            rep.add('warn', 'italic', '한글 기울임: 굵게(**)로 바꾸거나 뺀다. 그림 캡션만 예외', i, raw)
        if CLICHE.search(line):
            rep.add('warn', 'cliche', '상투어: 장면이나 숫자로 바로 들어간다', i, raw)
        if '**' in line and broken_bold(re.sub(r'`[^`]*`', '', raw)):
            rep.add('error', 'bold', '** 가 닫히지 않아 글자로 보인다. 닫는 ** 앞이 ) > 같은 문장부호면 바로 뒤에 글자를 붙이지 않는다: '
                    "'**[이슈](주소)**에' → '[**이슈**](주소)에'", i, raw)
        nocode = re.sub(r'`[^`]*`', '', raw)  # line 은 태그까지 지운 것이라 태그를 볼 때는 이것을 쓴다
        if YOUTUBE_IFRAME.search(nocode):
            rep.add('info', 'embed', '원문 유튜브 iframe 은 발행해도 재생기로 남는다 (이 스킬이 2026-12-23 에 공개 글로 잰 기록). '
                    'width · height 는 지워지고 768×430 으로 그려진다 (좁은 화면에서는 폭만 줄고 높이 430). '
                    '그림 한 장으로 두고 싶으면 snip.py youtube(썸네일 링크)', i, raw)
        for url in re.findall(r'!\[[^\]]*\]\(\s*<?([^)\s>]+)', nocode) + re.findall(r'<img\b[^>]*\bsrc\s*=\s*["\']([^"\']+)', nocode, re.I):
            if not re.match(r'(https?:)?//|data:', url, re.I):
                rep.add('warn', 'image', f'올리지 않은 그림 경로 ({url[:50]}): 그대로 발행하면 그림이 깨진다. '
                        '벨로그 편집기에 그림을 끌어 놓아 올리고 나온 주소로 바꾼다', i, raw)
        if EMBED.search(line):
            rep.add('error', 'embed', '임베드 문법은 발행 화면에서 변환되지 않고 글자로 남는다 (!youtube · !twitter 는 2026-12-23 공개 글 기록, '
                    '!codepen · !codesandbox 는 같은 문법이라 같다고 본다). 유튜브는 snip.py youtube '
                    '(재생기가 필요하면 원문 <iframe src="https://www.youtube.com/embed/ID">), 그 밖은 snip.py linkcard 로 바꾼다', i, raw)
        if re.match(r'\s*[-*] \[[xX]\]', raw):
            rep.add('warn', 'checkbox', '체크된 체크리스트: 발행하면 체크가 지워진다. ✅ 같은 글자로 쓴다', i, raw)
        if re.search(r'\]\(http://|src="http://', raw):
            rep.add('warn', 'http', 'http 그림 · 링크: https 로 바꾼다', i, raw)
        prev_is_img = bool(IMG_LINE.match(raw))
    return fence_langs


def render_failed(rep, why):
    # 렌더 검사가 빠지면 지워지는 태그 · 스타일을 하나도 못 본 것이다. 결과가 깨끗해 보여도 통과가 아니다
    saved, rep.levels = rep.levels, {}  # --warn render 로도 내리지 않는다
    rep.add('error', 'render', f'렌더 재현을 못 돌렸다 ({why}). 발행하면 지워지는 태그 · 속성 · 스타일과 코드 언어는 '
            '이번에 하나도 보지 않았다. 이 결과로 통과라고 하지 말고 '
            '`python3 scripts/velog_craft.py doctor --fix` 로 설치한 뒤 다시 돌린다', first=True)
    rep.levels = saved


def lint_render(md, fence_langs, rep):
    try:
        out = subprocess.run(['node', str(RENDER), '--langs'], capture_output=True, text=True, check=True).stdout
        langs = set(json.loads(out))
    except (FileNotFoundError, subprocess.CalledProcessError, json.JSONDecodeError) as e:
        render_failed(rep, type(e).__name__)
        return
    for i, lang in fence_langs:
        if lang and lang.split()[0] not in langs:
            rep.add('warn', 'lang', f'코드 언어 `{lang}`: 벨로그가 색을 입히지 않는다 (markup 으로 처리). '
                    f'json · diff · http · toml 은 목록에 없다', i)
    with tempfile.NamedTemporaryFile('w', suffix='.md', encoding='utf-8', delete=False) as f:
        f.write(md)
        tmp = Path(f.name)
    try:
        r = subprocess.run(['node', str(RENDER), str(tmp), '--json'], capture_output=True, text=True)
    finally:
        tmp.unlink(missing_ok=True)
    try:
        if r.returncode not in (0, 1):  # 렌더러는 지워지는 것이 있으면 1, 없으면 0
            raise ValueError(f'끝 상태 {r.returncode} {r.stderr.strip()[:40]}')
        stripped = json.loads(r.stdout)
        if not isinstance(stripped, list):
            raise ValueError('목록이 아닌 출력')
    except (ValueError, json.JSONDecodeError) as e:
        render_failed(rep, f'{type(e).__name__}: {e}'[:80])
        return
    iframe_lines = [x for x in md.split('\n') if re.search(r'<iframe\b', x, re.I)]
    youtube_only = bool(iframe_lines) and all(YOUTUBE_IFRAME.search(x) for x in iframe_lines)
    for s in stripped:
        where = lines_with(md, s['what'])
        if s['what'].startswith('<iframe') and not lines_with(md, '<iframe>'):
            continue  # 임베드 문법이 낳은 iframe 은 [embed] 가 줄 번호와 함께 알린다
        if s['what'] in ('<iframe width>', '<iframe height>') and youtube_only:
            continue  # 유튜브 iframe 은 크기만 지워지고 768×430 으로 그려진다. [embed] 참고가 알린다
        if s['what'] in ('<input disabled>', '<input checked>'):
            continue  # 빈 체크박스는 화면도 같은 빈 칸이다. 체크가 지워지는 [x] 는 [checkbox] 가 알린다
        hint = hint_for(s['what'])
        if s['what'].startswith('<span style') and not where:
            # 글쓴이가 쓴 span 이 없으면 수식(\colorbox 등)이 만든 style 이다
            where = lines_with_text(md, r'\\colorbox|\\fcolorbox')
            hint = '수식 \\colorbox 의 배경색은 발행하면 지워진다. **굵게** 로 바꾼다'
        rep.add('error', 'render', f'발행하면 지워짐: {s["what"]} ×{s["lost"]}'
                + (f'  ({where})' if where else '')
                + (f'  (예: {s["example"]})' if s.get('example') else '') + (f'  → {hint}' if hint else ''))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('file')
    ap.add_argument('--body', action='store_true')
    ap.add_argument('--terms', action='append', default=[])
    ap.add_argument('--project', action='append', default=[])
    ap.add_argument('--off', default='')
    ap.add_argument('--error', default='')
    ap.add_argument('--warn', default='')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()

    def names(v):
        return {x.strip() for x in v.split(',') if x.strip()}

    off = C.lint_off() | names(a.off)
    levels = C.lint_levels()
    levels.update({r: 'warn' for r in names(a.warn)})
    levels.update({r: 'error' for r in names(a.error)})
    unknown = (off | set(levels)) - set(RULES)
    if unknown:
        print(f'모르는 검사 이름: {", ".join(sorted(unknown))} (있는 것: {", ".join(RULES)})', file=sys.stderr)
        sys.exit(2)
    src = None if a.file == '-' else Path(a.file)
    text = sys.stdin.read() if src is None else src.read_text(encoding='utf-8')
    md = body_of(text, a.body)

    terms, sources = [], []
    try:
        for f, label in C.term_sources(src, a.terms, a.project):
            pats = C.read_terms(f)
            sources.append(f'{label}: {C.expand(f).name} ({len(pats)}줄)')
            terms += [(p, label) for p in pats]
    except (OSError, ValueError, re.error) as e:
        print(f'단어 목록을 못 읽었다: {e}', file=sys.stderr)
        sys.exit(2)

    rep = Report(off, levels)
    fence_langs = lint_lines(md, rep)
    lint_terms(md, rep, terms)
    lint_leaks(md, rep)
    lint_comments(md, rep)
    lint_wrap(md, rep)
    if 'render' not in off or 'lang' not in off:
        lint_render(md, fence_langs, rep)

    text_only = re.sub(r'```.*?```', '', md, flags=re.S)
    n_img = len(re.findall(r'!\[[^\]]*\]\(|<img\b', text_only))
    n_chars = len(re.sub(r'\s|!\[[^\]]*\]\([^)]*\)|<[^>]+>|\[[^\]]*\]\([^)]*\)', '', text_only))
    rep.add('info', 'stats', f'본문 글자 {n_chars:,}자 (공백 · 링크 · 태그 뺌), 그림 {n_img}장'
            + (f', 그림 한 장당 {n_chars // n_img:,}자' if n_img else ''))
    rep.add('info', 'stats', '단어 목록: ' + (' · '.join(sources) if sources else '없음 (설정 · --terms 로 더한다)'))

    if a.json:
        print(json.dumps(rep.items, ensure_ascii=False, indent=1))
    else:
        for title, key in (('고칠 것', 'error'), ('확인할 것', 'warn'), ('참고', 'info')):
            xs = rep.items[key]
            if not xs:
                continue
            print(f'■ {title} ({len(xs)})')
            for x in xs:
                where = f'{x["line"]}행 ' if x['line'] else ''
                tag = '' if x['rule'] == 'stats' else f'[{x["rule"]}] '
                print(f'  {where}{tag}{x["msg"]}' + (f' | {x["text"]}' if x['text'] else ''))
        if not rep.items['error'] and not rep.items['warn']:
            print('■ 걸린 것 없음')
    sys.exit(1 if rep.items['error'] else 0)


if __name__ == '__main__':
    main()

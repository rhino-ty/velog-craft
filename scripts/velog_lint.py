#!/usr/bin/env python3
"""벨로그에 붙여 넣기 전에 원고를 점검한다.

세 갈래를 본다. 줄마다 [검사 이름] 이 붙고, 이름으로 끌 수 있다 (--off 또는 설정의 lint.off).

  문체 (AI 티 · 공개 글 예절)
    dash       한국어 문장의 엠대쉬 · 엔대쉬 · 세미콜론 · `--`            고칠 것
    corner     낫표 「」 『』                                             고칠 것
    profanity  욕                                                         고칠 것
    italic     본문 한글 기울임 (그림 바로 아래 캡션 줄은 괜찮다)          고칠 것
    cliche     '알아보겠습니다' 같은 상투어                                확인할 것
  공개
    terms      단어 목록에 걸린 단어 (내부 정보일 수 있는 것)              확인할 것
               목록은 설정의 terms · 원고 경로로 고른 프로젝트의 terms · --terms 파일
  렌더 (벨로그 발행 화면 재현, scripts/render/velog-render.mjs)
    render     발행 화면에서 지워지는 태그 · 속성 · 스타일 (대안을 같이 알린다)  고칠 것
               2026-12 부터 글쓴이가 쓴 style 은 전부 지워진다: 형광펜 · 글자색 · 밑줄 · 키보드 상자 span 포함
    embed      !youtube[…] 같은 임베드 문법 (발행 화면에서 변환되지 않고 글자로 남는다)  고칠 것
               원문 <iframe src=youtube…> 은 남는지 확인하지 못했다                     확인할 것
    bold       닫히지 않는 ** (발행 화면은 CommonMark 규칙이라 '**[링크](주소)**에' 처럼
               닫는 ** 앞이 문장부호이고 뒤에 글자가 붙으면 ** 가 글자로 보인다)          고칠 것
    lang       벨로그가 색을 입히지 않는 코드 언어                         확인할 것
    checkbox   체크된 체크리스트 (발행하면 체크가 지워진다)                 확인할 것
    http       http 그림 · 링크                                            확인할 것

쓰는 법:
  velog_lint.py 원고.md                     원고 전체가 본문
  velog_lint.py 원고.md --body              ```markdown 코드블록 안, 또는 ===== 줄 다음부터를 본문으로 본다
  velog_lint.py - < 원고.md                 표준 입력
  velog_lint.py 원고.md --project 이름      설정의 그 프로젝트 단어 목록을 더한다 (원고 경로로도 자동으로 고른다)
  velog_lint.py 원고.md --terms 목록.txt    단어 목록을 더한다 (여러 번 줄 수 있다, .md 면 ```velog-terms 블록)
  velog_lint.py 원고.md --off dash,italic   검사 끄기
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
    (r'^<iframe', 'iframe 은 허용 밖 주소면 빈 상자가 된다. 유튜브는 snip.py youtube(썸네일 링크), 그 밖은 snip.py linkcard'),
    (r'^<img style', '그림 크기는 width 속성으로 (snip.py img)'),
    (r'^<\w+ style=', '정렬 · 크기 style 은 지워진다. 그림은 원래 가운데, 글자 크기는 제목(##)으로'),
]


def lines_with(md, what):
    # '<span style="color:…">' → span 태그에 style 이 있는 행, '<svg>' → <svg 가 있는 행 (코드 블록 밖)
    m = re.match(r'<([\w-]+)(?:[ ]([\w-]+))?', what)
    if not m:
        return ''
    tag, attr = m.group(1), m.group(2)
    pat = re.compile(rf'<{tag}\b' + (rf'[^>]*\b{attr}\s*=' if attr else ''), re.I)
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
RULES = ['dash', 'corner', 'profanity', 'italic', 'cliche', 'terms', 'render', 'embed', 'bold', 'lang', 'checkbox',
         'http']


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
    def __init__(self, off):
        self.off = off
        self.items = {'error': [], 'warn': [], 'info': []}

    def add(self, level, rule, msg, line=None, text=''):
        if rule in self.off:
            return
        self.items[level].append({'rule': rule, 'line': line, 'msg': msg, 'text': text.strip()[:80]})


def lint_lines(md, rep, terms):
    in_fence = False
    fence_langs = []
    prev_is_img = False
    for i, raw in enumerate(md.split('\n'), 1):
        if raw.strip().startswith('```'):
            if not in_fence:
                fence_langs.append((i, raw.strip().lstrip('`').strip()))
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
                    rep.add('error', 'dash', f'{name}: 마침표로 끊거나 콜론 · 괄호 · 접속부사로 바꾼다', i, raw)
            if re.search(r'[가-힣]\s?--\s?[가-힣]|[가-힣] -- ', line):
                rep.add('error', 'dash', '`--`: 엠대쉬와 같다', i, raw)
        if re.search(r'[「」『』]', line):
            rep.add('error', 'corner', "낫표: 작은따옴표 ' ' 로 바꾼다", i, raw)
        if PROFANITY.search(line):
            rep.add('error', 'profanity', '욕: 담담한 표현이나 가벼운 속어로 바꾼다', i, raw)
        if re.search(r'(?<![*\w])\*(?!\*)[^*\n]*[가-힣][^*\n]*(?<!\*)\*(?!\*)', line) and not prev_is_img:
            rep.add('error', 'italic', '한글 기울임: 굵게(**)로 바꾸거나 뺀다. 그림 캡션만 예외', i, raw)
        if CLICHE.search(line):
            rep.add('warn', 'cliche', '상투어: 장면이나 숫자로 바로 들어간다', i, raw)
        for pat, src in terms:
            if re.search(pat, line):
                rep.add('warn', 'terms', f'내부 정보일 수 있음 ({src}: {pat}). 공개해도 되는 값인지 확인', i, raw)
        if '**' in line and broken_bold(re.sub(r'`[^`]*`', '', raw)):
            rep.add('error', 'bold', '** 가 닫히지 않아 글자로 보인다. 닫는 ** 앞이 ) > 같은 문장부호면 바로 뒤에 글자를 붙이지 않는다: '
                    "'**[이슈](주소)**에' → '[**이슈**](주소)에'", i, raw)
        if re.search(r'<iframe[^>]*youtube', line):
            rep.add('warn', 'embed', '원문 유튜브 iframe 은 남는지 확인하지 못했다. 확실하게는 snip.py youtube(썸네일 링크)', i, raw)
        if EMBED.search(line):
            rep.add('error', 'embed', '임베드 문법은 발행 화면에서 변환되지 않고 글자로 남는다 (!youtube · !twitter 실측, '
                    '!codepen · !codesandbox 는 같은 문법이라 같다고 본다). 유튜브는 snip.py youtube, '
                    '그 밖은 snip.py linkcard 로 바꾼다', i, raw)
        if re.match(r'\s*[-*] \[[xX]\]', raw):
            rep.add('warn', 'checkbox', '체크된 체크리스트: 발행하면 체크가 지워진다. ✅ 같은 글자로 쓴다', i, raw)
        if re.search(r'\]\(http://|src="http://', raw):
            rep.add('warn', 'http', 'http 그림 · 링크: https 로 바꾼다', i, raw)
        prev_is_img = bool(IMG_LINE.match(raw))
    return fence_langs


def lint_render(md, fence_langs, rep):
    try:
        out = subprocess.run(['node', str(RENDER), '--langs'], capture_output=True, text=True, check=True).stdout
        langs = set(json.loads(out))
    except (FileNotFoundError, subprocess.CalledProcessError, json.JSONDecodeError) as e:
        rep.add('warn', 'render', f'렌더 재현을 못 돌렸다 ({type(e).__name__}). '
                f'`python3 scripts/velog_craft.py doctor --fix` 로 설치한다')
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
    for s in json.loads(r.stdout or '[]'):
        where = lines_with(md, s['what'])
        if s['what'].startswith('<iframe') and not lines_with(md, '<iframe>'):
            continue  # 임베드 문법이 낳은 iframe 은 [embed] 가 줄 번호와 함께 알린다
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
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()

    off = C.lint_off() | {x.strip() for x in a.off.split(',') if x.strip()}
    unknown = off - set(RULES)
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

    rep = Report(off)
    fence_langs = lint_lines(md, rep, terms)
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

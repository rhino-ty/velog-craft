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
    render     미리보기에는 보이지만 발행하면 지워지는 태그 · 속성 · 스타일   고칠 것
    embed      임베드 문법이 한 줄에 혼자 있지 않음                       고칠 것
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
EMBED_ALONE = re.compile(r'\s*!(youtube|twitter|codesandbox|codepen)\[[^\]]+\]\s*')
RULES = ['dash', 'corner', 'profanity', 'italic', 'cliche', 'terms', 'render', 'embed', 'lang', 'checkbox', 'http']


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
        if EMBED.search(line) and not EMBED_ALONE.fullmatch(raw):
            rep.add('error', 'embed', '임베드는 한 줄에 그것만 둔다 (앞뒤에 글자가 있으면 변환되지 않는다)', i, raw)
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
        rep.add('error', 'render', f'발행하면 지워짐: {s["what"]} ×{s["lost"]}'
                + (f'  (예: {s["example"]})' if s.get('example') else ''))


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

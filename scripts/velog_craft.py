#!/usr/bin/env python3
"""velog-craft 설정과 점검.

  velog_craft.py init --user 아이디 [--voice 문체.md] [--terms 목록]   설정 파일 만들기
  velog_craft.py project 이름 --match 경로조각 --terms 목록 [--voice 문체.md]   프로젝트 추가 · 갱신
  velog_craft.py show                                                  지금 설정과 연결된 파일
  velog_craft.py doctor [--fix] [--online]                             돌아가는 데 필요한 것 점검

설정 파일 위치와 형식은 scripts/vc_config.py 맨 위 설명.
"""
import argparse
import json
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vc_config as C  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RENDER_DIR = ROOT / 'scripts' / 'render'
CHROME_CANDIDATES = [
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
    '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
    'google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'microsoft-edge',
]


def find_chrome():
    import os
    env = os.environ.get('CHROME')
    for c in ([env] if env else []) + CHROME_CANDIDATES:
        p = shutil.which(c) or (c if Path(c).exists() else None)
        if p:
            return p
    return None


def save(cfg):
    p = C.config_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'저장: {p}')


def abspath(x):
    return str(C.expand(x).resolve())


def cmd_init(a):
    cfg = C.load()
    if cfg and not a.force:
        sys.exit(f'설정이 이미 있다: {C.config_path()}  (덮어쓰려면 --force, 고치려면 파일을 직접 연다)')
    cfg = {'username': a.user.lstrip('@')}
    if a.voice:
        cfg['voice'] = abspath(a.voice)
    if a.terms:
        cfg['terms'] = [abspath(t) for t in a.terms]
    cfg.setdefault('projects', [])
    cfg.setdefault('lint', {'off': []})
    save(cfg)


def cmd_project(a):
    cfg = C.load()
    if not cfg:
        sys.exit('설정이 없다. init 먼저')
    prs = [p for p in cfg.setdefault('projects', []) if C.nfc(p.get('name')) != C.nfc(a.name)]
    pr = {'name': a.name, 'match': a.match or [], 'terms': [abspath(t) for t in a.terms or []]}
    if a.voice:
        pr['voice'] = abspath(a.voice)
    cfg['projects'] = prs + [pr]
    save(cfg)


def check_file(path, label, terms=False):
    p = C.expand(path)
    if not p.exists():
        return f'✗ {label}: 파일이 없다 {p}'
    if terms:
        try:
            n = len(C.read_terms(p))
        except Exception as e:  # noqa: BLE001
            return f'✗ {label}: {e}'
        return f'✓ {label}: {p} (단어 {n}줄)'
    return f'✓ {label}: {p}'


def cmd_show(_a):
    cfg = C.load()
    print(f'설정: {C.config_path()}' + ('' if cfg else '  (없음. init 으로 만든다)'))
    if not cfg:
        return
    print(f'아이디: {cfg.get("username", "(없음)")}')
    if cfg.get('voice'):
        print(check_file(cfg['voice'], '문체'))
    else:
        print('· 문체 파일 없음: 스킬의 ref/voice.md 기본값을 쓴다')
    for t in cfg.get('terms', []):
        print(check_file(t, '공통 단어 목록', terms=True))
    for pr in cfg.get('projects', []):
        print(f'프로젝트 {pr.get("name")}  (원고 경로에 {pr.get("match")} 가 있으면 자동)')
        for t in pr.get('terms', []):
            print('  ' + check_file(t, '단어 목록', terms=True))
        if pr.get('voice'):
            print('  ' + check_file(pr['voice'], '문체'))
    lint = cfg.get('lint', {})
    for key, what in (('off', '꺼 둔 검사'), ('error', '고칠 것으로 올린 검사'), ('warn', '확인할 것으로 내린 검사')):
        if lint.get(key):
            print(f'{what}: {", ".join(lint[key])}')


def version(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip()
    except (FileNotFoundError, subprocess.CalledProcessError):
        return None


def cmd_doctor(a):
    bad = 0

    def line(ok, msg, fix=''):
        nonlocal bad
        bad += 0 if ok else 1
        print(('✓ ' if ok else '✗ ') + msg + (f'\n    → {fix}' if fix and not ok else ''))

    line(sys.version_info >= (3, 8), f'python {sys.version.split()[0]}', 'python 3.8 이상')
    node = version(['node', '--version'])
    major = int(node.lstrip('v').split('.')[0]) if node else 0
    line(major >= 18, f'node {node or "없음"}', 'node 18 이상을 설치한다 (렌더 재현 · 검사기에 필요)')
    installed = (RENDER_DIR / 'node_modules' / 'sanitize-html').exists()
    if not installed and a.fix and node:
        print('  npm ci 를 돌린다…')
        subprocess.run(['npm', 'ci', '--no-audit', '--no-fund'], cwd=RENDER_DIR, check=False)
        installed = (RENDER_DIR / 'node_modules' / 'sanitize-html').exists()
    line(installed, '렌더 재현 패키지 (scripts/render/node_modules)', f'cd "{RENDER_DIR}" && npm ci   (또는 doctor --fix)')
    if installed and node:
        r = subprocess.run(['node', str(RENDER_DIR / 'velog-render.mjs'), '--self-test'], capture_output=True, text=True)
        line(r.returncode == 0, '렌더 재현 자체 시험', (r.stdout + r.stderr).strip()[:300])
    chrome = find_chrome()
    line(bool(chrome), f'썸네일용 크롬: {chrome or "없음"}', 'Chrome · Chromium · Edge 중 하나. 다른 곳에 있으면 CHROME=경로')
    cfg = C.load()
    line(bool(cfg.get('username')), f'설정: {C.config_path()}', 'velog_craft.py init --user 아이디')
    for t in cfg.get('terms', []) + [t for p in cfg.get('projects', []) for t in p.get('terms', [])]:
        msg = check_file(t, '단어 목록', terms=True)
        line(msg.startswith('✓'), msg[2:])
    for v in [cfg.get('voice')] + [p.get('voice') for p in cfg.get('projects', [])]:
        if v:
            msg = check_file(v, '문체')
            line(msg.startswith('✓'), msg[2:])
    if a.online:
        from velog_api import API  # 주소는 velog_api.py 한 곳에 둔다
        try:
            req = urllib.request.Request(API, data=b'{"query":"{__typename}"}',
                                         headers={'Content-Type': 'application/json', 'User-Agent': 'velog-craft'})
            ok = urllib.request.urlopen(req, timeout=10).status == 200
        except Exception:  # noqa: BLE001
            ok = False
        line(ok, f'velog API ({API})', '네트워크 확인. 시리즈 · 글 읽기만 안 되고 나머지는 된다')
    print('문제 없음' if not bad else f'문제 {bad}개')
    sys.exit(1 if bad else 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('init')
    p.add_argument('--user', required=True)
    p.add_argument('--voice')
    p.add_argument('--terms', action='append')
    p.add_argument('--force', action='store_true')
    p = sub.add_parser('project')
    p.add_argument('name')
    p.add_argument('--match', action='append')
    p.add_argument('--terms', action='append')
    p.add_argument('--voice')
    sub.add_parser('show')
    p = sub.add_parser('doctor')
    p.add_argument('--fix', action='store_true')
    p.add_argument('--online', action='store_true')
    a = ap.parse_args()
    {'init': cmd_init, 'project': cmd_project, 'show': cmd_show, 'doctor': cmd_doctor}[a.cmd](a)


if __name__ == '__main__':
    main()

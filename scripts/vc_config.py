"""velog-craft 사용자 설정 읽기 (다른 스크립트가 불러 쓴다).

설정은 스킬 밖에 둔다. 스킬은 누구나 같은 것을 쓰고, 내 문체 · 내 프로젝트의 내부 정보 단어는
내 컴퓨터의 설정 파일이 가리키는 곳에 둔다.

  위치: $VELOG_CRAFT_HOME/config.json  (없으면 ~/.config/velog-craft/config.json)

  {
    "username": "벨로그 아이디",
    "voice": "내 문체 파일 경로 (.md)",
    "terms": ["모든 글에 쓰는 단어 목록 경로"],
    "projects": [
      {"name": "프로젝트 이름",
       "match": ["원고 경로에 이 글자가 들어 있으면 이 프로젝트"],
       "terms": ["이 프로젝트 글에만 쓰는 단어 목록 경로"],
       "voice": "이 프로젝트 글에만 더할 문체 파일 (선택)"}
    ],
    "lint": {"off": ["끌 검사 이름"], "error": ["고칠 것으로 올릴 검사"], "warn": ["확인할 것으로 내릴 검사"]}
  }

단어 목록 파일은 두 꼴을 읽는다.
  .txt : 한 줄에 정규식 하나. # 로 시작하는 줄은 주석
  .md  : 문서 안의 ```velog-terms 코드블록. 블록 안은 .txt 와 같다
         (문서가 원본이고 검사기는 그 블록만 읽는다. 목록을 문서 밖에 따로 두지 않아도 된다)
"""
import json
import os
import re
import sys
import unicodedata
from pathlib import Path


def nfc(s):
    # macOS 파일 이름은 한글이 NFD(자모 분리)로 오기도 한다. 비교 전에 NFC 로 맞춘다
    return unicodedata.normalize('NFC', str(s))


def home():
    return Path(os.environ.get('VELOG_CRAFT_HOME') or Path.home() / '.config' / 'velog-craft')


def config_path():
    return home() / 'config.json'


def load():
    p = config_path()
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding='utf-8'))
    except json.JSONDecodeError as e:
        sys.exit(f'설정 파일이 JSON 이 아니다: {p} ({e})')


def expand(path):
    return Path(os.path.expandvars(os.path.expanduser(path)))


def username(cli_value=None):
    u = cli_value or load().get('username')
    if not u:
        sys.exit('벨로그 아이디를 모른다. --user 아이디 를 주거나 '
                 '`python3 scripts/velog_craft.py init --user 아이디` 로 설정을 만든다')
    return u.lstrip('@')


def read_terms(path):
    """단어 목록 파일 하나를 읽어 (정규식 문자열, 줄 번호) 목록을 돌려준다."""
    p = expand(path)
    text = p.read_text(encoding='utf-8')
    if p.suffix.lower() in ('.md', '.markdown'):
        blocks = re.findall(r'^(`{3,})velog-terms[^\n]*\n(.*?)\n\1\s*$', text, re.S | re.M)
        if not blocks:
            raise ValueError(f'{p}: ```velog-terms 코드블록이 없다')
        lines = '\n'.join(b[1] for b in blocks).split('\n')
    else:
        lines = text.split('\n')
    out = []
    for i, line in enumerate(lines, 1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        re.compile(line)  # 틀린 정규식은 여기서 바로 알린다
        out.append(line)
    return out


def projects_for(src_path, names=()):
    """원고 경로나 --project 이름으로 해당 프로젝트 설정을 고른다."""
    cfg = load()
    src = nfc(Path(src_path).resolve()) if src_path else ''
    picked = []
    for pr in cfg.get('projects', []):
        by_name = nfc(pr.get('name', '')) in {nfc(n) for n in names}
        by_path = src and any(nfc(m) in src for m in pr.get('match', []))
        if by_name or by_path:
            picked.append(pr)
    unknown = {nfc(n) for n in names} - {nfc(p.get('name', '')) for p in cfg.get('projects', [])}
    if unknown:
        sys.exit(f'설정에 없는 프로젝트: {", ".join(sorted(unknown))}')
    return picked


def term_sources(src_path=None, extra=(), names=()):
    """검사에 쓸 단어 목록 파일들: 설정의 공통 목록 + 고른 프로젝트 목록 + --terms."""
    cfg = load()
    files = [(f, '공통') for f in cfg.get('terms', [])]
    for pr in projects_for(src_path, names):
        files += [(f, pr.get('name', '?')) for f in pr.get('terms', [])]
    files += [(f, '--terms') for f in extra]
    return files


def lint_off():
    return set(load().get('lint', {}).get('off', []))


def lint_levels():
    # 검사 수준 바꾸기: {'dash': 'error', 'cliche': 'warn'} 꼴. error 가 warn 보다 앞선다
    lint = load().get('lint', {})
    levels = {r: 'warn' for r in lint.get('warn', [])}
    levels.update({r: 'error' for r in lint.get('error', [])})
    return levels

#!/usr/bin/env python3
"""velog 공개 GraphQL(v3.velog.io/graphql)로 글 · 시리즈를 읽는다. 쓰기는 하지 않는다.

v2.velog.io 는 2026-12 에 응답을 멈췄다. v3 는 인자를 input: {...} 하나로 받는다.

  velog_api.py series [--user 아이디]              시리즈 이름 · 글 수 (이름 짓는 꼴 확인용)
                                                   날짜 칸은 시리즈를 마지막으로 고친 날(updated_at)이다.
                                                   시리즈를 시작한 해가 아니니 '2024년 시리즈' 처럼 읽지 않는다
  velog_api.py posts [--user 아이디] [--n 30]      최근 글 제목 · 시리즈 · 태그 · 발행일
  velog_api.py post 슬러그 [--user 아이디] [--md]   글 하나의 정보 (--md 면 본문 마크다운만 출력)
  velog_api.py url 슬러그 [--user 아이디]           글 주소

인증 없이 공개 글만 읽는다. 비공개 · 임시 저장 글은 안 보인다.
--user 를 주지 않으면 설정 파일의 username 을 쓴다 (scripts/vc_config.py).
"""
import argparse
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vc_config as C  # noqa: E402

API = 'https://v3.velog.io/graphql'


def gql(query, variables=None):
    req = urllib.request.Request(
        API, data=json.dumps({'query': query, 'variables': variables or {}}).encode(),
        headers={'Content-Type': 'application/json', 'User-Agent': 'velog-craft'})
    try:
        d = json.load(urllib.request.urlopen(req, timeout=20))
    except OSError as e:
        sys.exit(f'벨로그 API 에 닿지 못했다 ({API}): {e}. 주소가 또 바뀌었으면 velog.io 글 화면의 네트워크 요청에서 graphql 주소를 찾는다')
    if d.get('errors'):
        sys.exit(json.dumps(d['errors'], ensure_ascii=False))
    return d['data']


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['series', 'posts', 'post', 'url'])
    ap.add_argument('slug', nargs='?')
    ap.add_argument('--user')
    ap.add_argument('--n', type=int, default=30)
    ap.add_argument('--md', action='store_true')
    a = ap.parse_args()
    a.user = C.username(a.user)

    if a.cmd == 'series':
        rows = gql('query($u:String!){seriesList(input:{username:$u}){name url_slug posts_count updated_at}}',
                   {'u': a.user})['seriesList']
        print('마지막 수정일  글 수  시리즈 이름   (날짜는 시리즈를 마지막으로 고친 날, 시작한 날이 아니다)')
        for r in sorted(rows, key=lambda r: r['updated_at'], reverse=True):
            print(f"{r['updated_at'][:10]}  {r['posts_count']:>3}편  {r['name'].strip()}")
    elif a.cmd == 'posts':
        out, cursor = [], None
        while len(out) < a.n:
            batch = gql('query($u:String!,$c:ID,$l:Int){posts(input:{username:$u,cursor:$c,limit:$l})'
                        '{id title url_slug released_at tags series{name}}}',
                        {'u': a.user, 'c': cursor, 'l': min(50, a.n - len(out))})['posts']
            if not batch:
                break
            out += batch
            cursor = batch[-1]['id']
        for p in out:
            s = (p.get('series') or {}).get('name', '')
            print(f"{p['released_at'][:10]}  {p['title']}" + (f"   [{s}]" if s else '')
                  + (f"   #{' #'.join(p['tags'])}" if p['tags'] else '') + f"\n            슬러그: {p['url_slug']}")
    elif a.cmd in ('post', 'url'):
        if not a.slug:
            sys.exit('슬러그가 필요하다')
        if a.cmd == 'url':
            print(f'https://velog.io/@{a.user}/{a.slug}')
            return
        p = gql('query($u:String!,$s:String!){post(input:{username:$u,url_slug:$s}){title thumbnail short_description '
                'tags is_private released_at updated_at series{name url_slug} body}}',
                {'u': a.user, 's': a.slug})['post']
        if not p:
            sys.exit('글이 없다 (비공개거나 슬러그가 다르다)')
        if a.md:
            print(p['body'])
            return
        body = p.pop('body')
        p['body_chars'] = len(body)
        p['url'] = f'https://velog.io/@{a.user}/{urllib.parse.quote(a.slug)}'
        print(json.dumps(p, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()

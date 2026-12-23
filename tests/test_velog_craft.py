"""velog-craft 시험.  python3 -m unittest discover -s tests -v

네트워크 없이 돈다. 렌더 재현이 필요한 시험은 scripts/render/node_modules 가 없으면 건너뛴다.
"""
import json
import os
import subprocess
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
S = ROOT / 'scripts'
RENDER = S / 'render' / 'velog-render.mjs'
HAS_RENDER = (S / 'render' / 'node_modules' / 'sanitize-html').exists()


def run(args, stdin=None, env=None):
    e = dict(os.environ)
    e.update(env or {})
    return subprocess.run(args, input=stdin, capture_output=True, text=True, env=e)


def py(script, *args, **kw):
    return run([sys.executable, str(S / script), *args], **kw)


class Isolated(unittest.TestCase):
    """사용자 설정이 시험에 섞이지 않게 빈 설정 폴더를 쓴다."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        self.env = {'VELOG_CRAFT_HOME': str(self.home / 'cfg')}

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        p = self.home / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8')
        return p

    def lint(self, md, *args, path='post.md'):
        p = self.write(path, md)
        r = py('velog_lint.py', str(p), '--json', *args, env=self.env)
        self.assertIn(r.returncode, (0, 1), r.stderr)
        return json.loads(r.stdout), r.returncode


@unittest.skipUnless(HAS_RENDER, 'scripts/render 에서 npm ci 가 필요하다')
class SnippetsSurvivePublish(unittest.TestCase):
    """snip.py 가 내놓는 조각은 전부 발행 후에도 남아야 한다. 이 스킬의 약속."""

    CASES = [
        ['key', 'Ctrl', 'Shift', 'P'], ['texcolor', 'Error'], ['texcolor', 'OK', '--tone', 'mint'],
        ['badge', 'Next.js', '--hex', '000000', '--logo', 'nextdotjs'],
        ['stack', 'react', 'typescript'], ['counter', 'slug', '--user', 'someone'],
        ['velocard', '--user', 'someone'], ['ghcard', 'owner/repo'], ['side', 'https://a.b/1.png', 'https://a.b/2.png'],
        ['img', 'https://a.b/1.png', '--width', '60%'], ['progress', '70', '--label', '진행'],
        ['youtube', 'dQw4w9WgXcQ', '--start', '30'],
    ]
    # 발행하면 지워져서 만들지 않는 조각. 멈추고 대안을 알려야 한다
    GONE = [['hl', '형광펜'], ['color', '빨강'], ['underline', '밑줄'], ['divider']]

    def test_gone_snippets_refuse_with_alternative(self):
        for case in self.GONE:
            with self.subTest(case=case):
                r = py('snip.py', *case)
                self.assertNotEqual(r.returncode, 0)
                self.assertEqual(r.stdout, '')
                self.assertRegex(r.stderr, r'굵게|---')

    def test_every_snippet_survives(self):
        for case in self.CASES:
            with self.subTest(case=case):
                snip = py('snip.py', *case)
                self.assertEqual(snip.returncode, 0, snip.stderr)
                r = run(['node', str(RENDER), '-', '--json'], stdin=f'문단\n\n{snip.stdout}\n')
                self.assertEqual(json.loads(r.stdout), [], f'{case} → {r.stdout}')


@unittest.skipUnless(HAS_RENDER, 'scripts/render 에서 npm ci 가 필요하다')
class Render(unittest.TestCase):
    def strips(self, md):
        r = run(['node', str(RENDER), '-', '--json'], stdin=md)
        return {x['what'] for x in json.loads(r.stdout)}

    def test_self_test(self):
        self.assertEqual(run(['node', str(RENDER), '--self-test']).returncode, 0)

    def test_known_strips(self):
        self.assertIn('<mark>', self.strips('<mark>a</mark>'))
        self.assertIn('<details>', self.strips('<details><summary>a</summary>b</details>'))
        self.assertIn('<span style="font-size:…">', self.strips('<span style="font-size: 20px;">a</span>'))
        self.assertIn('<rect>', self.strips('<svg><rect width="1" height="1"/></svg>'))
        self.assertIn('<a rel>', self.strips('<a href="https://a.b" rel="noopener">a</a>'))
        # 2026-12-23 실측: 글쓴이 style · svg · 임베드
        self.assertIn('<span style="color:…">', self.strips('<span style="color: #fa5252;">a</span>'))
        self.assertIn('<span style="background-color:…">',
                      self.strips('<span style="background-color: #fff3bf; color: #212529;">a</span>'))
        self.assertIn('<span style="border-width:…">',
                      self.strips('<span style="border-width: 0 0 2.5px 0; border-style: solid;">a</span>'))
        self.assertIn('<svg>', self.strips('<svg width="10" height="10"><path d="M0 0H10V10H0Z"/></svg>'))
        self.assertIn('<iframe>', self.strips('!youtube[abc]'))
        self.assertIn('<span style="background-color:…">', self.strips('$\\colorbox{#fff3bf}{x}$'))

    def test_known_keeps(self):
        self.assertEqual(self.strips('<img src="https://a.b/c.png" alt="x" width="50%" height="100">'), set())
        self.assertEqual(self.strips('[![x](https://a.b/c.png)](https://a.b)'), set())
        self.assertEqual(self.strips('<div class="box">a</div>'), set())
        self.assertEqual(self.strips('<a href="https://a.b" target="_blank">a</a>'), set())
        self.assertEqual(self.strips('$x^2$'), set())
        self.assertEqual(self.strips('$H_2O$'), set())
        self.assertEqual(self.strips('$\\sqrt{2}$'), set())  # KaTeX 가 그리는 svg 는 남는다
        self.assertEqual(self.strips('$\\color{#fa5252}{\\text{x}}$'), set())

    def test_langs(self):
        langs = set(json.loads(run(['node', str(RENDER), '--langs']).stdout))
        self.assertTrue({'typescript', 'dart', 'docker', 'bash'} <= langs)
        self.assertNotIn('json', langs)


class Lint(Isolated):
    def rules(self, report, level):
        return [x['rule'] for x in report[level]]

    def test_style_rules(self):
        md = '이건 맞다 — 아니다.\n「낫표」를 썼다.\n*기울인 한글* 문장.\n오늘은 리액트에 대해 알아보겠습니다.\n'
        rep, code = self.lint(md, '--off', 'render,lang')
        self.assertEqual(code, 1)
        errs = self.rules(rep, 'error')
        for r in ('dash', 'corner', 'italic'):
            self.assertIn(r, errs)
        self.assertIn('cliche', self.rules(rep, 'warn'))

    def test_english_dash_and_code_are_fine(self):
        md = 'Bjork (1992) — A New Theory.\n\n`a; b — c` 는 코드라 괜찮다.\n\n```bash\necho "한글 — 코드"\n```\n'
        rep, code = self.lint(md, '--off', 'render,lang')
        self.assertEqual(self.rules(rep, 'error'), [])

    def test_caption_italic_is_fine(self):
        rep, _ = self.lint('![그림](https://a.b/c.png)\n*그림 설명은 기울여도 된다*\n', '--off', 'render,lang')
        self.assertNotIn('italic', self.rules(rep, 'error'))

    def test_off(self):
        rep, code = self.lint('이건 맞다 — 아니다.\n', '--off', 'dash,render,lang')
        self.assertEqual(code, 0)

    def test_unknown_rule_is_usage_error(self):
        p = self.write('p.md', 'a')
        self.assertEqual(py('velog_lint.py', str(p), '--off', 'nope', env=self.env).returncode, 2)

    def test_embed_is_error_even_alone(self):
        # 2026-12-23 실측: 혼자 있는 줄이어도 iframe 으로 바뀌지 않고 글자로 남는다
        for md in ('영상: !youtube[abc]\n', '!youtube[abc]\n', '!twitter[a/status/1]\n'):
            with self.subTest(md=md):
                rep, _ = self.lint(md, '--off', 'render,lang')
                self.assertIn('embed', self.rules(rep, 'error'))
        rep, _ = self.lint('```\n!youtube[abc]\n```\n', '--off', 'render,lang')
        self.assertNotIn('embed', self.rules(rep, 'error'))

    @unittest.skipUnless(HAS_RENDER, 'scripts/render 에서 npm ci 가 필요하다')
    def test_highlighter_span_is_error_with_alternative(self):
        md = '결론.\n\n<span style="background-color: #fff3bf; color: #212529;">배포는 3분 만에 끝났어요.</span>\n'
        rep, code = self.lint(md)
        self.assertEqual(code, 1)
        renders = [x for x in rep['error'] if x['rule'] == 'render']
        self.assertTrue(renders, rep)
        self.assertTrue(all('굵게' in x['msg'] and '3행' in x['msg'] for x in renders), renders)

    def test_bold_commonmark_flanking(self):
        # 2026-12-23 실측: 발행 화면에서 이 두 꼴은 ** 가 글자로 남았다
        for md in ('**[이슈](https://a.b)**에 남긴다.\n', '문제 **<span>화면</span>**도 붙인다.\n'):
            with self.subTest(md=md):
                rep, _ = self.lint(md, '--off', 'render,lang')
                self.assertIn('bold', self.rules(rep, 'error'))
        for md in ('**굵게**, **둘째**를 붙였다.\n', '[**이슈**](https://a.b)에 남긴다.\n', '**결론.** 다음 문장\n',
                   '`**코드**는` 괜찮다\n'):
            with self.subTest(md=md):
                rep, _ = self.lint(md, '--off', 'render,lang')
                self.assertNotIn('bold', self.rules(rep, 'error'))

    @unittest.skipUnless(HAS_RENDER, 'scripts/render 에서 npm ci 가 필요하다')
    def test_fenced_embed_does_not_hide_real_iframe(self):
        rep, code = self.lint('```\n!youtube[abc]\n```\n\n<iframe src="https://example.com"></iframe>\n')
        self.assertEqual(code, 1)
        self.assertTrue(any(x['rule'] == 'render' and 'iframe' in x['msg'] for x in rep['error']), rep)

    @unittest.skipUnless(HAS_RENDER, 'scripts/render 에서 npm ci 가 필요하다')
    def test_colorbox_hint(self):
        rep, code = self.lint('문단\n\n$\\colorbox{#fff3bf}{x}$\n')
        self.assertEqual(code, 1)
        msg = ' '.join(x['msg'] for x in rep['error'] if x['rule'] == 'render')
        self.assertIn('colorbox', msg)
        self.assertIn('3행', msg)

    @unittest.skipUnless(HAS_RENDER, 'scripts/render 에서 npm ci 가 필요하다')
    def test_surviving_markup_is_clean(self):
        md = ('**굵게** 와 `Ctrl` + `V`.\n\n> 인용\n\n$x^2$ 와 $\\color{#fa5252}{\\text{Error}}$\n\n'
              '<img src="https://a.b/c.png" alt="그림" width="60%">\n\n<a href="https://a.b" target="_blank">링크</a>\n')
        rep, code = self.lint(md)
        self.assertEqual([x for x in rep['error'] if x['rule'] == 'render'], [])
        self.assertEqual(code, 0, rep)

    def test_terms_from_markdown_block(self):
        terms = self.write('map.md', '# 글에 쓰지 않는 것\n\n```velog-terms\n# 돈\n월\\s?매출\n```\n')
        rep, _ = self.lint('이번 달 월 매출은 비밀.\n', '--terms', str(terms), '--off', 'render,lang')
        self.assertIn('terms', self.rules(rep, 'warn'))

    def test_project_terms_by_path_with_nfd(self):
        # macOS 는 한글 폴더 이름을 NFD 로 준다. 설정의 match 는 NFC 로 적혀 있어도 맞아야 한다
        terms = self.write('t.txt', '비밀단어\n')
        nfd_dir = unicodedata.normalize('NFD', '사이드 프로젝트')
        cfg = {'username': 'u', 'projects': [{'name': '사이드', 'match': ['사이드 프로젝트'], 'terms': [str(terms)]}]}
        self.write('cfg/config.json', json.dumps(cfg, ensure_ascii=False))
        rep, _ = self.lint('여기 비밀단어 있다.\n', '--off', 'render,lang', path=f'{nfd_dir}/post.md')
        self.assertIn('terms', self.rules(rep, 'warn'))
        rep, _ = self.lint('여기 비밀단어 있다.\n', '--off', 'render,lang', path='other/post.md')
        self.assertNotIn('terms', self.rules(rep, 'warn'))

    def test_body_block(self):
        p = self.write('p.md', '설정\n\n````markdown\n본문 — 대쉬\n````\n')
        r = py('velog_lint.py', str(p), '--body', '--json', '--off', 'render,lang', env=self.env)
        self.assertIn('dash', [x['rule'] for x in json.loads(r.stdout)['error']])


class Config(Isolated):
    def test_init_show_project(self):
        voice = self.write('voice.md', '# 문체')
        terms = self.write('t.txt', 'a\n')
        self.assertEqual(py('velog_craft.py', 'init', '--user', '@me', '--voice', str(voice), env=self.env).returncode, 0)
        self.assertEqual(py('velog_craft.py', 'project', 'p', '--match', 'x', '--terms', str(terms), env=self.env).returncode, 0)
        cfg = json.loads((self.home / 'cfg' / 'config.json').read_text())
        self.assertEqual(cfg['username'], 'me')
        self.assertEqual(cfg['projects'][0]['name'], 'p')
        out = py('velog_craft.py', 'show', env=self.env).stdout
        self.assertIn('단어 1줄', out)

    def test_init_refuses_overwrite(self):
        py('velog_craft.py', 'init', '--user', 'a', env=self.env)
        self.assertNotEqual(py('velog_craft.py', 'init', '--user', 'b', env=self.env).returncode, 0)

    def test_username_required(self):
        r = py('snip.py', 'counter', 'slug', env=self.env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('--user', r.stdout + r.stderr)

    def test_md_without_block_is_error(self):
        sys.path.insert(0, str(S))
        import vc_config
        p = self.write('x.md', '# 블록 없음')
        with self.assertRaises(ValueError):
            vc_config.read_terms(p)


if __name__ == '__main__':
    unittest.main()

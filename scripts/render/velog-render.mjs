#!/usr/bin/env node
// velog.io 글 화면의 마크다운 렌더를 로컬에서 재현한다.
//
// 바탕 코드: github.com/velog-io/velog (MIT, Copyright (c) 2024 Chaf, Inc.)
//   apps/web/src/components/MarkdownRender/utils.ts  (htmlFilter = sanitize-html 설정)
//   apps/web/src/lib/remark/embedPlugin.ts · prismPlugin.ts · apps/web/src/lib/katexWhiteList.ts
//   라이선스 전문은 저장소의 THIRD_PARTY_NOTICES.md
//
// 2026-12 에 velog.io 의 글 화면이 새 클라이언트로 바뀌었다. 본문은 서버가 만든 HTML 이고 정화 설정은
// 공개되어 있지 않다. 그래서 '발행 화면' 쪽은 공개 글의 원문(GraphQL body)과 화면 HTML 을 대조한 실측에 맞췄다
// (근거와 표본: ref/velog-renderer.md). 위 바탕 코드와 다른 곳:
//   1. 글쓴이가 쓴 HTML 의 style 속성은 태그를 가리지 않고 지워진다 (span 의 color · background-color 포함)
//   2. 글쓴이가 쓴 <svg> 는 통째로 지워진다. KaTeX 가 수식을 그리려고 만드는 svg 와 style 은 남는다
//      → 정화가 KaTeX 보다 먼저 글쓴이 HTML 에 걸리는 것처럼 동작한다. 그래서 KaTeX 전에 지운다
//   3. KaTeX 가 만든 span 의 style 에서도 background-color 는 지워진다 (\colorbox 의 배경이 사라진다)
//   4. !youtube[…] 같은 임베드 문법이 iframe 으로 바뀌지 않고 글자로 남는다
//   5. img 는 src · alt · width · height 가 남는다
//   6. 코드 언어에 dart · docker 를 더한다 (옛 글 화면 기준. 새 화면에서는 다시 재지 않았다)
//
// 미리보기: 옛 글쓰기 화면의 미리보기는 정화를 거치지 않았다. 새 편집기(CodeMirror 6)의 미리보기가 어떤지는
//           확인하지 못했다. 이 스크립트는 '정화 없는 렌더'와 '발행 화면 재현'의 차이를 보고한다.
//
// 쓰는 법:
//   node velog-render.mjs 글.md                 → 발행 시 지워지는 것 보고   (글.md 자리에 - 를 주면 표준 입력)
//   node velog-render.mjs 글.md --out 결과.html  → 발행 화면 HTML(간단한 벨로그풍 CSS 포함)도 쓴다
//   node velog-render.mjs 글.md --json           → 보고를 JSON 으로
//   node velog-render.mjs --langs                → 색이 입혀지는 코드 언어 이름
//   node velog-render.mjs --self-test            → 설치 점검 (알려진 입력 몇 개)
// 끝 상태: 지워지는 것이 있으면 exit 1, 없으면 0.

import { readFileSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import sanitize from 'sanitize-html'
import remark from 'remark'
import remarkParse from 'remark-parse'
import breaks from 'remark-breaks'
import remark2rehype from 'remark-rehype'
import math from 'remark-math'
import slug from 'remark-slug'
import raw from 'rehype-raw'
import katex from 'rehype-katex'
import stringify from 'rehype-stringify'
import visit from 'unist-util-visit'
import { Parser } from 'htmlparser2'

const require = createRequire(import.meta.url)

// ── prismPlugin (Velog 가 불러오는 언어만. 목록에 없는 언어는 markup 으로 처리된다)
const Prism = require('prismjs')
globalThis.Prism = Prism
export const PRISM_LANGS = [
  'bash', 'typescript', 'javascript', 'markup-templating', 'jsx', 'css', 'python', 'go', 'scss',
  'java', 'c', 'cpp', 'csharp', 'graphql', 'tsx', 'php', 'aspnet', 'sql', 'swift', 'kotlin',
  'erlang', 'elixir', 'ruby', 'rust', 'yaml',
]
// 바꾼 것 2: dart · docker 를 더한다 (.min 이 아닌 파일로 불러온다)
for (const l of PRISM_LANGS) require(`prismjs/components/prism-${l}.min`)
require('prismjs/components/prism-dart')
require('prismjs/components/prism-docker')
PRISM_LANGS.push('dart', 'docker')

function prismPlugin() {
  function visitor(node) {
    const { value, lang } = node
    const highlighted = Prism.highlight(value, Prism.languages[lang] || Prism.languages.markup, lang)
    node.type = 'html'
    node.value = `<pre><code class="language-${lang}">${highlighted}</code></pre>`
  }
  return (tree) => visit(tree, 'code', visitor)
}

// ── embedPlugin (velog-io/velog 와 같은 동작)
const embedTypeRegex = /^!(youtube|twitter|codesandbox|codepen)$/
const converters = {
  youtube: (code) =>
    `<iframe class="embed" src="https://www.youtube.com/embed/${code}" frameborder="0" allow="accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe>`,
  twitter: (code) =>
    `<blockquote class="twitter-wrapper"><blockquote class="twitter-tweet" data-lang="ko"><a href="https://twitter.com/${code}"></a></blockquote></blockquote>`,
  codesandbox: (code) =>
    `<iframe class="embed" src="https://codesandbox.io/embed/${code}" sandbox="allow-modals allow-forms allow-popups allow-scripts allow-same-origin"></iframe>`,
  codepen: (code) =>
    `<iframe class="embed" scrolling="no" title="Tab Menu Layout2" src="https://codepen.io/${code}" frameborder="no" allowtransparency="true" allowfullscreen="true"></iframe>`,
}
function embedPlugin() {
  function visitor(node) {
    const { children } = node
    if (children.length < 2) return
    const index = children.findIndex((c) => c.value && c.value.match(embedTypeRegex))
    if (index === -1) return
    const sibling = children[index + 1]
    if (!sibling || sibling.type !== 'linkReference') return
    const type = embedTypeRegex.exec(children[index].value)[1]
    children[index].type = 'html'
    children[index].value = converters[type](sibling.label)
    children.splice(index + 1, 1)
  }
  return (tree) => visit(tree, 'paragraph', visitor)
}

// ── katexWhiteList (velog-io/velog 와 같은 목록)
const kTags = ['math', 'annotation', 'semantics', 'mtext', 'mn', 'mo', 'mi', 'mspace', 'mover', 'munder',
  'munderover', 'msup', 'msub', 'msubsup', 'mfrac', 'mroot', 'msqrt', 'mtable', 'mtr', 'mtd', 'mlabeledtr',
  'mrow', 'menclose', 'mstyle', 'mpadded', 'mphantom', 'mglyph', 'svg', 'path', 'line']
const kAttrs = Object.fromEntries(kTags.map((t) => [t, ['*']]))
// KaTeX 가 만든 span 에서 남는 style 속성 (바탕 코드의 목록에서 background-color 를 뺐다, 실측 3)
export const SPAN_STYLES = ['border-bottom-width', 'border-color', 'border-right-style',
  'border-right-width', 'border-top-width', 'border-style', 'border-width', 'bottom', 'color', 'height', 'left',
  'margin', 'margin-left', 'margin-right', 'margin-top', 'min-width', 'padding-left', 'position', 'top', 'width',
  'vertical-align']
const HEX_OR_RGB = [/^#(0x)?[0-9a-f]+$/i, /^rgb\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)$/]
const kStyles = { ...Object.fromEntries(SPAN_STYLES.map((s) => [s, [/.*/]])), color: HEX_OR_RGB }

// ── htmlFilter (velog-io/velog utils.ts 바탕. img 속성과 span 스타일 목록을 바꿨다)
export function htmlFilter(html) {
  const presanitized = html.replace(/ on\w+="[^"]*"/g, '')
  return sanitize(presanitized, {
    allowedTags: ['h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'blockquote', 'p', 'a', 'ul', 'ol', 'nl', 'li', 'b', 'i',
      'strong', 'em', 'strike', 'code', 'hr', 'br', 'div', 'table', 'thead', 'caption', 'tbody', 'tr', 'th', 'td',
      'pre', 'iframe', 'span', 'img', 'del', 'input', ...kTags],
    allowedAttributes: {
      a: ['href', 'name', 'target'],
      img: ['src', 'alt', 'width', 'height'], // 바꾼 것 1 (velog-io/velog 는 ['src'])
      iframe: ['src', 'allow', 'allowfullscreen', 'scrolling', 'class', 'title', 'frameborder'], // 2026-12-23: 유튜브 iframe 에 title · frameborder 가 남았다
      '*': ['class', 'id', 'aria-hidden'],
      span: ['style'],
      input: ['type'],
      ol: ['start'],
      ...kAttrs,
    },
    allowedStyles: {
      '*': {
        color: HEX_OR_RGB,
        'text-align': [/^left$/, /^right$/, /^center$/],
      },
      span: { ...kStyles },
    },
    allowedIframeHostnames: ['www.youtube.com', 'codesandbox.io', 'codepen.io'],
  })
}

// 글쓴이가 쓴 HTML 에 정화가 먼저 걸리는 부분 (실측 1 · 2). rehype-raw 다음, KaTeX 전에 돈다
function authorHtmlFilter() {
  function strip(node) {
    if (!node.children) return
    node.children = node.children.filter((c) => !(c.type === 'element' && c.tagName === 'svg'))
    for (const c of node.children) {
      if (c.type === 'element' && c.properties) delete c.properties.style
      strip(c)
    }
  }
  return (tree) => strip(tree)
}

function render(markdown, published) {
  let p = remark().use(breaks).use(remarkParse).use(slug).use(prismPlugin)
  if (!published) p = p.use(embedPlugin) // 실측 4: 발행 화면에서는 임베드가 변환되지 않는다
  p = p.use(remark2rehype, { allowDangerousHtml: true }).use(raw)
  if (published) p = p.use(authorHtmlFilter)
  p = p.use(math).use(katex).use(stringify)
  return new Promise((resolve, reject) => {
    p.process(markdown, (err, file) => (err ? reject(err) : resolve(String(file))))
  })
}

// 정화 없는 렌더 (옛 미리보기와 같은 것)
export const renderPreview = (markdown) => render(markdown, false)
// 발행 화면 재현
export const renderPublished = async (markdown) => htmlFilter(await render(markdown, true))

// ── 미리보기와 발행본 비교: (태그, 속성, 스타일 속성) 단위로 센다
function inventory(html) {
  const items = new Map()
  const add = (k, ctx) => {
    const e = items.get(k) || { n: 0, ctx }
    e.n += 1
    items.set(k, e)
  }
  let inBody = false
  const p = new Parser({
    onopentag(name, attrs) {
      if (name === 'body') { inBody = true; return }
      if (!inBody) return
      add(`<${name}>`, '')
      for (const [a, v] of Object.entries(attrs)) {
        if (a === 'style') {
          for (const decl of v.split(';')) {
            const [prop, ...rest] = decl.split(':')
            if (!prop.trim()) continue
            add(`<${name} style="${prop.trim()}:…">`, rest.join(':').trim())
          }
        } else if (a === 'src' && name === 'iframe') {
          let host = ''
          try { host = new URL(v).hostname } catch {}
          add(`<iframe src=${host}>`, v)
        } else {
          add(`<${name} ${a}>`, v.slice(0, 60))
        }
      }
    },
  })
  p.write(html)
  p.end()
  return items
}

// 벨로그 자신의 임베드 플러그인이 넣고 정화가 지우는 속성. 화면에 차이가 없어 보고하지 않는다
const HARMLESS = new Set(['<iframe frameborder>', '<iframe title>', '<iframe allowtransparency>', '<iframe sandbox>',
  '<blockquote data-lang>'])

export async function compare(markdown) {
  const preview = await renderPreview(markdown)
  const published = await renderPublished(markdown)
  const a = inventory(`<body>${preview}</body>`)
  const b = inventory(`<body>${published}</body>`)
  const stripped = []
  for (const [k, e] of a) {
    if (['<html>', '<head>', '<meta>', '<title>'].includes(k) || k.startsWith('<meta ') || k.startsWith('<html ')) continue
    if (HARMLESS.has(k)) continue
    const kept = b.get(k)?.n || 0
    if (kept < e.n) stripped.push({ what: k, lost: e.n - kept, example: e.ctx })
  }
  // 태그째 지워진 것은 그 태그의 속성 줄을 따로 보고하지 않는다 (<svg> 가 빠지면 <svg width> 는 당연하다)
  const lostTag = new Map(stripped.filter((s) => /^<[\w-]+>$/.test(s.what)).map((s) => [s.what.slice(1, -1), s.lost]))
  const folded = stripped.filter((s) => {
    const m = /^<([\w-]+)[ ]/.exec(s.what)
    return !(m && lostTag.has(m[1]) && s.lost <= lostTag.get(m[1]))
  })
  return { preview, published, stripped: folded }
}

// ── CLI
const isMain = import.meta.url === `file://${process.argv[1]}`
if (isMain) {
  const args = process.argv.slice(2)
  if (args.includes('--langs')) {
    // 코드 블록에 써서 색이 입혀지는 언어 이름(별칭 포함). 목록 밖 언어는 markup 으로 처리된다
    const keys = Object.keys(Prism.languages).filter((k) => typeof Prism.languages[k] === 'object')
    console.log(JSON.stringify(keys))
    process.exit(0)
  }
  if (args.includes('--self-test')) {
    const cases = [
      ['<mark>x</mark>', true], ['<span style="color: #fa5252;">x</span>', true],
      ['<span style="background-color: #fff3bf; color: #212529;">x</span>', true],
      ['<svg width="10" height="10"><path d="M0 0H10V10H0Z"/></svg>', true],
      ['<span style="font-size: 20px;">x</span>', true], ['<img src="https://a.b/c.png" width="50%">', false],
      ['<details><summary>a</summary>b</details>', true], ['!youtube[abc]', true],
      ['$x^2$', false], ['$\\sqrt{2}$', false], ['$\\color{#fa5252}{x}$', false], ['$\\colorbox{#fff3bf}{x}$', true],
    ]
    let fail = 0
    for (const [md, shouldStrip] of cases) {
      const { stripped } = await compare(md)
      if ((stripped.length > 0) !== shouldStrip) { fail++; console.log(`틀림: ${md} → ${JSON.stringify(stripped)}`) }
    }
    console.log(fail ? `자체 시험 ${fail}개 틀림` : `자체 시험 ${cases.length}개 통과`)
    process.exit(fail ? 1 : 0)
  }
  const file = args.find((x) => x === '-' || !x.startsWith('--'))
  if (!file) {
    console.error('쓰는 법: node velog-render.mjs 글.md|- [--out 결과.html] [--json] | --langs | --self-test')
    process.exit(2)
  }
  const md = readFileSync(file === '-' ? 0 : file, 'utf8')
  const { published, stripped } = await compare(md)
  const outIdx = args.indexOf('--out')
  if (outIdx !== -1) {
    const css = readFileSync(new URL('./preview.css', import.meta.url), 'utf8')
    writeFileSync(args[outIdx + 1], `<!doctype html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<style>${css}</style></head><body><main class="velog">${published}</main></body></html>`)
  }
  if (args.includes('--json')) {
    console.log(JSON.stringify(stripped, null, 2))
  } else if (stripped.length === 0) {
    console.log('발행해도 지워지는 것 없음')
  } else {
    console.log('정화 없는 렌더(미리보기)에는 있지만 발행 화면에서는 지워지는 것:')
    for (const s of stripped) console.log(`  ${s.what}  ×${s.lost}${s.example ? `   예: ${s.example}` : ''}`)
  }
  process.exit(stripped.length ? 1 : 0)
}

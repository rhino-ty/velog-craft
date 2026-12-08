#!/usr/bin/env node
// velog.io 글 화면의 마크다운 렌더를 로컬에서 재현한다.
//
// 바탕 코드: github.com/velog-io/velog (MIT, Copyright (c) 2024 Chaf, Inc.)
//   apps/web/src/components/MarkdownRender/utils.ts  (htmlFilter = sanitize-html 설정)
//   apps/web/src/lib/remark/embedPlugin.ts · prismPlugin.ts · apps/web/src/lib/katexWhiteList.ts
//   라이선스 전문은 저장소의 THIRD_PARTY_NOTICES.md
// 바꾼 것 (실제 글 화면에 맞춤, 근거는 ref/velog-renderer.md):
//   1. img 허용 속성: src → src · alt · width · height  (발행한 글의 DOM 에 alt · width 가 남는다)
//   2. 코드 언어에 dart · docker 를 더한다 (글 화면이 쓰는 클라이언트가 불러오는 언어)
// velog.io 의 글 보기 화면은 velog-io/velog 의 Next.js 앱이 아니라 예전 클라이언트(velopert/velog-client)가 그린다.
// 두 저장소의 렌더 로직은 위 두 가지 말고 같다.
//
// 핵심: 글쓰기 화면 미리보기는 htmlFilter 를 거치지 않는다.
//       그래서 미리보기에 보여도 발행하면 사라지는 것이 생긴다. 이 스크립트는 그 차이를 보고한다.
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
export const SPAN_STYLES = ['background-color', 'border-bottom-width', 'border-color', 'border-right-style',
  'border-right-width', 'border-top-width', 'border-style', 'border-width', 'bottom', 'color', 'height', 'left',
  'margin', 'margin-left', 'margin-right', 'margin-top', 'min-width', 'padding-left', 'position', 'top', 'width',
  'vertical-align']
const kStyles = Object.fromEntries(SPAN_STYLES.map((s) => [s, [/.*/]]))

// ── htmlFilter (velog-io/velog utils.ts 바탕, img 속성만 바꿈)
export function htmlFilter(html) {
  const presanitized = html.replace(/ on\w+="[^"]*"/g, '')
  return sanitize(presanitized, {
    allowedTags: ['h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'blockquote', 'p', 'a', 'ul', 'ol', 'nl', 'li', 'b', 'i',
      'strong', 'em', 'strike', 'code', 'hr', 'br', 'div', 'table', 'thead', 'caption', 'tbody', 'tr', 'th', 'td',
      'pre', 'iframe', 'span', 'img', 'del', 'input', ...kTags],
    allowedAttributes: {
      a: ['href', 'name', 'target'],
      img: ['src', 'alt', 'width', 'height'], // 바꾼 것 1 (velog-io/velog 는 ['src'])
      iframe: ['src', 'allow', 'allowfullscreen', 'scrolling', 'class'],
      '*': ['class', 'id', 'aria-hidden'],
      span: ['style'],
      input: ['type'],
      ol: ['start'],
      ...kAttrs,
    },
    allowedStyles: {
      '*': {
        color: [/^#(0x)?[0-9a-f]+$/i, /^rgb\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)$/],
        'text-align': [/^left$/, /^right$/, /^center$/],
      },
      span: { ...kStyles },
    },
    allowedIframeHostnames: ['www.youtube.com', 'codesandbox.io', 'codepen.io'],
  })
}

export function renderPreview(markdown) {
  return new Promise((resolve, reject) => {
    remark()
      .use(breaks).use(remarkParse).use(slug).use(prismPlugin).use(embedPlugin)
      .use(remark2rehype, { allowDangerousHtml: true })
      .use(raw).use(math).use(katex).use(stringify)
      .process(markdown, (err, file) => (err ? reject(err) : resolve(String(file))))
  })
}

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
  const published = htmlFilter(preview)
  const a = inventory(`<body>${preview}</body>`)
  const b = inventory(`<body>${published}</body>`)
  const stripped = []
  for (const [k, e] of a) {
    if (['<html>', '<head>', '<meta>', '<title>'].includes(k) || k.startsWith('<meta ') || k.startsWith('<html ')) continue
    if (HARMLESS.has(k)) continue
    const kept = b.get(k)?.n || 0
    if (kept < e.n) stripped.push({ what: k, lost: e.n - kept, example: e.ctx })
  }
  return { preview, published, stripped }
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
      ['<mark>x</mark>', true], ['<span style="color: #fa5252;">x</span>', false],
      ['<span style="font-size: 20px;">x</span>', true], ['<img src="https://a.b/c.png" width="50%">', false],
      ['<details><summary>a</summary>b</details>', true], ['!youtube[abc]', false],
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
    console.log('미리보기에는 보이지만 발행하면 지워지는 것:')
    for (const s of stripped) console.log(`  ${s.what}  ×${s.lost}${s.example ? `   예: ${s.example}` : ''}`)
  }
  process.exit(stripped.length ? 1 : 0)
}

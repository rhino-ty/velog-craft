# Third-party notices

## velog-io/velog

`scripts/render/velog-render.mjs` adapts the Markdown render and sanitize configuration from
[velog-io/velog](https://github.com/velog-io/velog):

- `apps/web/src/components/MarkdownRender/utils.ts` (`htmlFilter`)
- `apps/web/src/lib/remark/embedPlugin.ts`
- `apps/web/src/lib/remark/prismPlugin.ts`
- `apps/web/src/lib/katexWhiteList.ts`

Changes: `img` keeps `alt`, `width` and `height` (velog-io/velog keeps `src` only), and the Prism
language list adds `dart` and `docker` (checked against published posts on 2026-12-08). After velog.io
moved its post page to a new client in December 2026, the published-side render was changed again to
match public posts measured on 2026-12-23: author-written `style` attributes and `<svg>` are removed
before KaTeX runs, `background-color` is dropped from KaTeX span styles, and the embed plugin is not
applied (see `ref/velog-renderer.md`). Velog's own embed output loses a few iframe attributes to its
sanitizer; the report ignores those.

`velopert/velog-client`, which rendered velog.io's post page until December 2026, has no license file. No code was taken
from it; it was read only to confirm which tags and attributes survive.

```text
MIT License

Copyright (c) 2024 Chaf, Inc.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

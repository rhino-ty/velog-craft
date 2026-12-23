# velog-craft

An agent skill for writing, decorating, checking and thumbnailing posts on [velog](https://velog.io), the Korean developer blog platform. Works with Claude Code and any agent that reads `SKILL.md`. The skill itself is written in Korean, like velog.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![test](https://github.com/rhino-ty/velog-craft/actions/workflows/test.yml/badge.svg)](https://github.com/rhino-ty/velog-craft/actions/workflows/test.yml)
[![한국어](https://img.shields.io/badge/README-%ED%95%9C%EA%B5%AD%EC%96%B4-red)](README.ko.md)

## Why

velog's published page sanitizes HTML and drops a lot. Since December 2026 it drops every author-written `style` attribute, so `<span style>` highlighter, text color and underline (including what browser extensions such as Velog Editor Plus insert), inline `<svg>` and `!youtube[ID]` embed syntax no longer survive (a raw YouTube `<iframe>` still does, without its size). `<mark>`, `<details>` and `font-size` were already gone. These are exactly what an AI reaches for when asked to "highlight this".

velog-craft replays the published page locally, matched against public posts (source and samples in `ref/velog-renderer.md`), so the agent only emits markup that survives, reports anything that will be stripped, and names what to use instead.

## What it does

- **Decorations that survive**: keyboard keys as inline code, math-colored English and numbers, tech badges and stack rows, view counters, velog profile card, GitHub repo card, link cards from og:image, image width and side-by-side images, progress badges, YouTube thumbnail links (or a raw YouTube iframe when you want the player). A test renders every snippet through the sanitizer. Highlighter, text color, underline and SVG dividers refuse with an alternative.
- **Pre-publish lint**: stripped tags, attributes and styles with what to use instead (and a loud error when the local renderer is not installed, so a short report is never mistaken for a pass); embed syntax; paragraphs hard-wrapped at 80 columns, which velog renders as line breaks; local image paths that were never uploaded; values nobody should publish (private IPs, AWS keys and account IDs, Slack and Discord webhooks, tokens, private keys, internal hosts, email addresses, also inside code blocks); HTML comments, which are hidden on the page but readable through the public API; code languages velog does not highlight; mermaid blocks, which velog shows as plain code instead of a diagram; Korean style tells (em dash and semicolons in Korean prose, corner brackets, italic Hangul and clichés are warnings by default because style is a matter of taste, raise them with `lint.error` in your config; profanity is an error); words from your own "do not publish" lists.
- **Drafts in your voice**: reads your voice file, hands over a plain draft, then proposes decorations tied to specific sentences for you to pick.
- **Thumbnails**: 2:1 at 2400×1200 from HTML templates (plain title, photo with logo, Windows 98 setup wizard, Windows 98 error cascade).
- **Read-only API**: your series names, title patterns and post bodies via velog's public GraphQL.

It never publishes. You paste and post.

## Install

```
/plugin marketplace add rhino-ty/skills
/plugin install velog-craft@rhino-ty
```

or

```bash
npx skills add rhino-ty/velog-craft -g
```

Then once:

```bash
python3 scripts/velog_craft.py doctor --fix
python3 scripts/velog_craft.py init --user your-velog-id
```

Requires Python 3.8+, Node 18+, and Chrome, Chromium or Edge for thumbnails.

## Your voice and private words stay outside the skill

`~/.config/velog-craft/config.json` points at your own files: a voice file, word lists (plain regex `.txt`, or a fenced `velog-terms` block inside a Markdown document you already maintain), and per-project lists picked by the draft's path. Updating the skill never touches them. See [`ref/profile.md`](ref/profile.md).

## Evidence

What survives was measured on 2026-12-23 by comparing the raw markdown of public posts (velog's public GraphQL API) with the HTML of their published pages ([`ref/velog-renderer.md`](ref/velog-renderer.md)). The first release (2026-12-08) was checked against velog's source, but the new post page no longer exposes its sanitizer settings. If velog changes its renderer, results may drift. Issues are welcome.

The local renderer adapts code from [velog-io/velog](https://github.com/velog-io/velog) (MIT). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## License

MIT © Taeyeon Yoon ([rhino-ty](https://github.com/rhino-ty))

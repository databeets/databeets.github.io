# Design

## Context

See `proposal.md` for why and what, and `specs/one-page-site/spec.md` for behaviour. This change replaces a larger plan (a multi-page documentation site built with a site generator from the sibling repositories); that plan was dropped before anything was built and is listed in the proposal as possible later work. The repository is local and stays so until the owner says publish. The DNS for `databeets.xyz` already points at GitHub Pages.

## Goals / Non-Goals

**Goals:**

- A page a first-time visitor reads in about a minute, honest about what exists.
- Files that GitHub Pages serves as they are, so what is checked locally is exactly what is published.
- Privacy and origin rules enforced by a script anyone can rerun, not by review alone.

**Non-Goals:**

- More than one page, navigation, search, generated content, analytics, a contact form, or any interactivity.
- A licence, an author line, or links to repositories (see the proposal's assumptions).

## Decisions

### 1. Hand-written HTML and CSS, no generator

One page does not need a generator. Plain files mean no dependencies to pin or audit, nothing to install, no build to reproduce on GitHub, and the published bytes are the reviewed bytes. Rejected: Astro Starlight and Zensical (researched for the multi-page plan; worth it only with many pages); Jekyll (GitHub's default, but it would transform the files; `.nojekyll` turns it off).

### 2. Publishing from the `main` branch

GitHub Pages is set to "Deploy from a branch", `main`, root folder. With branch deployment, the `CNAME` file sets the custom domain. Rejected: a GitHub Actions workflow, which needs actions to pin and a secret for the private denylist, and ignores the `CNAME` file; nothing here needs building. The privacy and origin checks therefore run locally before every push, as the runbook says; `--live` reruns them against the published page.

### 3. The diagram: a public copy, reworded labels only

The owner's sketch lives in his private notes. The public copy is `assets/parts.excalidraw`, made by a script that loads the original, replaces the text of four labels, and keeps everything else, including the embedded logos and the scene settings. Each reworded label keeps its anchor: its right edge, its centre or its left edge stays where the original had it. Widths are measured with the Excalidraw library itself in headless Chrome. The PNG is rendered with the same library at 1.5 times scale (3030 by 1530 pixels) with the Excalifont handwriting font, so the drawing looks as it does in Excalidraw. The four labels, by element id and new text:

| Element | New text |
| --- | --- |
| `MR04P4Jg90wJbYyyfwIFm` (title of the dotted laptop outline) | `local env - dev laptop` |
| `1CqOxzSIgpq9SxDTaRju6` (note under "AI harness") | `opencode or` / `claude code` |
| `wzJz2lxTqjnqjtmQ6jfRE` (label on the arrow from Kaban to Jira) | `optional sync` |
| `DxacsmxQIzZFyIfgdmMyJ` (note at the bottom of the Kaban box) | `can be deployed in AWS (or Coolify, etc) for team/cloud` / `runs on a laptop or small server for a single machine` |

The original wording is not repeated here, because this repository will be public; the owner has it in his notes. `PARTS_ORIGINAL=<path> python3 -I scripts/check.py` compares the copy with the original on this machine and fails on any other difference. Rejected: redrawing the diagram (it is his own sketch, and he asked for it); an SVG export (the library's SVG export would need the font embedded to look right; the PNG is simpler and the `.excalidraw` file is the editable form).

### 4. Text alternative for the diagram

The image's `alt` says what it is and points to the list of parts below it, which `aria-describedby` also names. That list is the real text alternative: every box of the diagram in one line. The image links to its full-size file, which on a phone is the way to read the drawing. Rejected: a long `alt` text, which screen readers read as one unbroken string.

### 5. Status as a table with labelled pills

Each part has one label with its word (`Built`, `In progress`, `Planned`) and a colour, so the status never depends on colour alone. The table stacks into name, label and note on narrow screens instead of scrolling sideways. Statuses are as of 27 November 2026 and the date is on the page; the check holds the expected table, so changing a status means changing the check too, on purpose.

### 6. Privacy checks

`scripts/check.py`, standard-library Python, scans every file in the repository except the denylists themselves:

- `privacy/denylist.txt`, committed: general patterns only (e-mail addresses, home directories, private network addresses and local host names, job and home phrasings, links to private chat artifacts, credential formats). It names no person.
- `privacy/denylist-private.txt`, ignored by git: names, account names, host names and the like. The check refuses to run without it, and reports a match by file, line and entry number only, so the terms never reach a log.
- `privacy/allow.txt`: exact exceptions, by file and entry, each with a reason. Today it excuses only the spec's own planted examples.

PNG files are scanned through their text chunks (where tools put author names and paths), and the diagram's labels are scanned as plain text.

### 7. No other origins, no scripts

The page declares `Content-Security-Policy: default-src 'none'; img-src 'self'; style-src 'self'; base-uri 'none'; form-action 'none'` in a meta element (GitHub Pages cannot send headers), and `referrer: no-referrer`. Fonts are the system's own. The check reads every URL in the page, the stylesheet and the SVG files, and then loads the page in headless Chrome in both themes with a network log, failing on any request the page starts to another origin. There is no JavaScript at all; a second browser run with JavaScript turned off confirms the page and its images load.

### 8. Themes and widths

Colours are custom properties, redefined under `prefers-color-scheme: dark`; the check computes WCAG contrast for every text and background pair in both themes. The text column is 46rem; on screens wider than 64rem the diagram breaks out of the column up to 90rem. The layout check loads the page inside a fixed-width frame at 320, 390, 768, 1440 and 2560 pixels and measures its width; the frame's wrapper is served by the check itself and is not part of the site.

## Risks / Trade-offs

- [The private denylist is only as good as its entries] → The owner reviews and extends it (it has a placeholder for further private terms); the committed patterns catch the general shapes regardless.
- [Hand-written HTML can drift from the spec] → The check encodes the content rules (headings, lanes, gates, status table) and fails on drift.
- [The diagram is a raster image] → The Excalidraw source is published beside it; the full-size PNG stays legible when zoomed.
- [A status goes stale after publishing] → The page dates its statuses; changing one needs an edit to the page and the check.
- [Third-party names in the drawing (Slack, Jira, AWS and others)] → Listed in the proposal's assumptions for the owner to confirm.

## Migration Plan

Nothing to migrate. Publishing follows `README.md`, "Publishing", on the owner's word; until then nothing leaves this machine. To take the page down later: switch Pages off in the repository's settings, or make the repository private.

## Open Questions

- Whether to add the optional AAAA records for the bare domain; the page works without them.

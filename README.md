# databeets.github.io

Source of the static website (`/` and `/primer/`) for the AI factory, served at `https://databeets.xyz/` by GitHub Pages from the `databeets` organisation.

The AI factory is a system in which signals (chat messages, pull requests, incidents) become cards on a kanban board, moving a card starts AI agents that plan, build and verify software, and a person decides at explicit gates. Kaban (server, CLI, MCP, Web UI with Timeline/Gantt view), `kaban-dispatcher`, `Kaban.app`, `Amy` (Org Brain starter, 24 skills, `amy-inlets`, `amy-docs`), `Amy.app`, `bouncer` (`v0.1.2`), and `Bouncer.app` (`v0.1.1`) are built and tested locally; issue-tracker sync remains planned. The site explains the system with diagrams, the Principal Engineer Primer, and honest status labels for what is built, in design, or planned.

Status: published at `https://databeets.xyz/` (refreshed on 2026-12-20 to add `bouncer` `v0.1.2` and `Bouncer.app` `v0.1.1`). The design decisions behind it are under "Design notes" below; `scripts/check.py` is the contract for the pages.

## What is here

| Path | What it is |
| --- | --- |
| `index.html` | The landing page (`/`). No scripts. |
| `primer/index.html` | The Principal Engineer Primer (`/primer/`). No scripts. |
| `assets/site.css` | Shared stylesheet; light and dark follow the system setting. |
| `assets/parts.png`, `assets/parts.excalidraw` | The parts diagram, rendered and as an Excalidraw file anyone can open at excalidraw.com. |
| `assets/primer-architecture.png`, `assets/primer-architecture.excalidraw` | The Primer multimodal architecture diagram, rendered and Excalidraw source. |
| `assets/primer-rhythm.png`, `assets/primer-rhythm.excalidraw` | The Primer daily/weekly rhythm diagram, rendered and Excalidraw source. |
| `assets/mark.svg`, `assets/favicon.svg`, `assets/favicon-32.png`, `assets/favicon-16.png`, `assets/apple-touch-icon.png` | The databeets logo (a beet), as the page's mark and icons. It is the project's own original drawing. |
| `AGENTS.md` | Instructions and privacy rules for AI coding agents working in this repository. |
| `CNAME` | `databeets.xyz`, the custom domain for GitHub Pages. |
| `.nojekyll` | Empty; tells GitHub Pages to serve the files as they are. |
| `LICENSE` | MIT licence. |
| `privacy/denylist.txt` | Patterns that must never appear in this repository or on the page. |
| `privacy/allow.txt` | Reviewed exceptions to the denylists, each with a reason. |
| `privacy/denylist-private.txt` | Private terms (names, accounts, hosts). Kept on this machine only: git ignores it, and the check refuses to run without it. |
| `scripts/check.py` | Every check: files, privacy, other origins, no scripts, links, content, status, diagram, themes, and the browser checks. |
| `scripts/screenshots.sh` | Light and dark screenshots at phone and desktop widths. |
| `reports/screenshots/primer-light.png` | Local light-mode screenshot of `/primer/` (gitignored; generated under `reports/`). |

There is no build step and nothing to install. The files are served exactly as they are.

## Preview

Open `index.html` in a browser, or serve the folder to see it as GitHub Pages will:

```
python3 -m http.server 8000 --bind 127.0.0.1
```

then open `http://127.0.0.1:8000/`.

## Checks

From the repository root. Needs Python 3 and Google Chrome (for the browser checks and the screenshots):

```
python3 -I scripts/check.py            # every check; exits 0 when all pass
python3 -I scripts/check.py --static   # without the browser
scripts/screenshots.sh                 # reports/screenshots/{phone,desktop}-{light,dark}.png
```

## Publishing

Steps marked **(owner)** need the owner's own accounts. Publishing to GitHub Pages was completed on 2026-12-01 (with the Enforce HTTPS toggle in step 8 remaining to check in repo Settings).

Already done (2026-11-27): the DNS records for `databeets.xyz` point at GitHub Pages: the four A records for the bare domain (`185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`) and a `www` CNAME to `databeets.github.io`. The mail records were left unchanged. Optional AAAA records (`2606:50c0:8000::153` to `2606:50c0:8003::153`) can be added later. Check with `dig +short A databeets.xyz` and `dig +short CNAME www.databeets.xyz`.

1. **(owner)** Confirm that the page may be made public (the review answers that still hold are under "Design notes" below). Done on 2026-11-28: the owner approved the page and published it publicly to `github.com/databeets/databeets.github.io` and `https://databeets.xyz/` on 2026-12-01.
2. Run `python3 -I scripts/check.py`. It must exit 0.
3. **(owner)** The identity for public commits was chosen on 2026-11-28: the owner's usual Git identity, as configured on his machine, so nothing is set in this repository. The history is made with it from the first commit.
4. **(owner)** Create the public repository `databeets/databeets.github.io`, empty (no README, licence or `.gitignore` from GitHub). An organisation's Pages site must use exactly this name.
5. **(owner)** Verify the domain for the organisation: in the organisation's settings, under Pages, add `databeets.xyz`. GitHub shows a TXT record named `_github-pages-challenge-databeets` (full name `_github-pages-challenge-databeets.databeets.xyz`) and a value. Add it at the registrar, wait until `dig +short TXT _github-pages-challenge-databeets.databeets.xyz` shows it, then press Verify. Verifying stops anyone else's repository from claiming the domain.
6. **(owner)** Push, on his explicit word: `git remote add origin https://github.com/databeets/databeets.github.io.git` and `git push -u origin main`.
7. **(owner)** In the repository's settings, under Pages, set the source to "Deploy from a branch", branch `main`, folder `/` (root). The `CNAME` file sets the custom domain; check that `databeets.xyz` is shown there and the DNS check passes.
8. **(owner)** Once the certificate is issued (this can take up to an hour), tick Enforce HTTPS.
9. Check the live page: `https://databeets.xyz/` answers 200; `http://databeets.xyz/` and `https://www.databeets.xyz/` redirect to it; `python3 -I scripts/check.py --live https://databeets.xyz/` passes.

## Repository rules

See `AGENTS.md`: public repository on `github.com/databeets` (commit and push only when the owner asks), nothing personal or from private notes.

## Design notes

The page was first built as an OpenSpec change (proposal, design, spec, tasks); that folder is retired and these notes keep what was decided there. `scripts/check.py` is the contract for the pages: what they must say, privacy, no other origins, no scripts, themes and widths. This section does not repeat it.

### Decisions that still hold

Reviewed by the owner on 2026-11-27, kept as built:

- No author name on the pages; the footer says only "databeets".
- No roadmap dates, decision history or names of planned repositories.
- English only, with no visitor statistics of any kind.
- Third-party product names may appear where the page or the diagram shows a real integration or harness (today Slack, GitHub, Calendar, Email, Claude, Antigravity, OpenCode, Pi and the macOS Keychain).
- The diagram's Excalidraw source is offered for download beside the PNG.
- The databeets organisation's own logo is the mark and the icons.
- Every part has a status word and an as-of date.

Dropped as stale: "no licence" (an MIT `LICENSE` exists), "no links to repositories" (the primer links to `github.com/databeets`), "local only until the owner says publish" (published 2026-12-01), the fixed list of third-party names (Jira, AWS and Coolify are gone from the diagram), the diagram labels "boba MenuApp" and "user /me" (no longer drawn), the Kaban "Built" date, the commit-identity and co-author choices (see Publishing and `AGENTS.md`).

### Rejected alternatives

- **Astro Starlight, Zensical**: researched for a multi-page documentation site; worth it only with many pages. Two plain pages need no generator, so there is nothing to pin, install or reproduce, and the published bytes are the reviewed bytes.
- **Jekyll**: GitHub's default, but it would transform the files. `.nojekyll` turns it off.
- **A GitHub Actions deploy**: needs actions to pin and a secret for the private denylist, and ignores `CNAME`. Pages deploys from `main`, root; the checks run locally before every push, and `--live` reruns them against the published page.
- **Redrawing the diagram**: it is the owner's own sketch and he asked for it.
- **An SVG export**: it would need the font embedded to look right. The PNG is simpler and the `.excalidraw` file is the editable form.
- **A long `alt` text**: screen readers read it as one unbroken string. The `alt` says what the image is and points to the list of parts below it (`aria-describedby`), which is the real text alternative.

### Diagram relabel rule

The first diagram was a public copy of a private sketch with four labels reworded and everything else kept, including embedded logos and scene settings. A reworded label keeps its anchor: right edge, centre or left edge stays where the original had it. The original wording is deliberately not recorded in this repository.

| Element id | New text |
| --- | --- |
| `MR04P4Jg90wJbYyyfwIFm` (title of the dotted laptop outline) | `local env - dev laptop` |
| `1CqOxzSIgpq9SxDTaRju6` (note under "AI harness") | `opencode or` / `claude code` |
| `wzJz2lxTqjnqjtmQ6jfRE` (label on the arrow from Kaban to the issue tracker) | `optional sync` |
| `DxacsmxQIzZFyIfgdmMyJ` (note at the bottom of the Kaban box) | `can be deployed in AWS (or Coolify, etc) for team/cloud` / `runs on a laptop or small server for a single machine` |

These ids no longer exist in `assets/parts.excalidraw`: the diagram has since been redrawn (parts v5). The rule stands for any future public copy of a private sketch: reword only labels that refer to the owner's job or home, say which in this table, and keep the rest. `check.py` still carries the old ids and, when `PARTS_ORIGINAL` points at an original `.excalidraw` file, compares the copy with it; with the redrawn diagram that comparison needs its id list updated first.

Rendering: the PNG is rendered with the Excalidraw library itself in headless Chrome, with the Excalifont handwriting font, so it looks as it does in Excalidraw. The first version was 1.5 times scale (3030 by 1530 pixels); the current `assets/parts.png` is 3375 by 1775. Label widths are measured with the same library.

### Possible later work

- A multi-page documentation site with a generator such as Astro Starlight.
- Pages generated from the Kaban API description and the design assets; a roadmap page.
- Optional AAAA records for the bare domain (the page works without them).

### Taking the site down

Switch Pages off in the repository's settings, or make the repository private.

## Licence

MIT. See [LICENSE](LICENSE).

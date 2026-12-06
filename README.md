# databeets.github.io

Source of the one-page website for the AI factory, to be served at `https://databeets.xyz/` by GitHub Pages from the `databeets` organisation.

The AI factory is a system in which signals (chat messages, pull requests, incidents) become cards on a kanban board, moving a card starts AI agents that plan, build and verify software, and a person decides at explicit gates. Kaban (server, CLI, MCP, Web UI with Timeline/Gantt view), `kaban-dispatcher`, `Kaban.app`, `Amy` (Org Brain starter, 24 skills, `amy-inlets`, `amy-docs`), and `Amy.app` are built and tested locally; issue-tracker sync remains planned. The page explains this in a minute, with the parts diagram, and says plainly what is built, in design or planned.

Status: published at `https://databeets.xyz/` (refreshed on 2026-12-05 for the Kaban, dispatcher, Amy, unified XDG config, and macOS apps release). Its specs are in `openspec/specs/one-page-site/`; the OpenSpec change it was built from is archived in `openspec/changes/archive/2026-11-28-add-one-page-site/`.

## What is here

| Path | What it is |
| --- | --- |
| `index.html` | The page. No scripts. |
| `assets/site.css` | Its only stylesheet; light and dark follow the system setting. |
| `assets/parts.png`, `assets/parts.excalidraw` | The parts diagram, rendered and as an Excalidraw file anyone can open at excalidraw.com. |
| `assets/mark.svg`, `assets/favicon.svg`, `assets/favicon-32.png`, `assets/favicon-16.png`, `assets/apple-touch-icon.png` | The databeets logo (a beet), as the page's mark and icons. It is the project's own original drawing. |
| `CNAME` | `databeets.xyz`, the custom domain for GitHub Pages. |
| `.nojekyll` | Empty; tells GitHub Pages to serve the files as they are. |
| `LICENSE` | MIT licence. |
| `privacy/denylist.txt` | Patterns that must never appear in this repository or on the page. |
| `privacy/allow.txt` | Reviewed exceptions to the denylists, each with a reason. |
| `privacy/denylist-private.txt` | Private terms (names, accounts, hosts). Kept on this machine only: git ignores it, and the check refuses to run without it. |
| `scripts/check.py` | Every check: files, privacy, other origins, no scripts, links, content, status, diagram, themes, and the browser checks. |
| `scripts/screenshots.sh` | Light and dark screenshots at phone and desktop widths. |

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

1. **(owner)** Confirm that the page may be made public (the review answers are recorded in `openspec/changes/archive/2026-11-28-add-one-page-site/proposal.md`, "Confirmed at review"; this confirmation and the commit identity in step 3 are its "Remaining assumptions"). Done on 2026-11-28: the owner approved the page and published it publicly to `github.com/databeets/databeets.github.io` and `https://databeets.xyz/` on 2026-12-01.
2. Run `python3 -I scripts/check.py`. It must exit 0.
3. **(owner)** The identity for public commits was chosen on 2026-11-28: the owner's usual Git identity, as configured on his machine, so nothing is set in this repository. The history is made with it from the first commit.
4. **(owner)** Create the public repository `databeets/databeets.github.io`, empty (no README, licence or `.gitignore` from GitHub). An organisation's Pages site must use exactly this name.
5. **(owner)** Verify the domain for the organisation: in the organisation's settings, under Pages, add `databeets.xyz`. GitHub shows a TXT record named `_github-pages-challenge-databeets` (full name `_github-pages-challenge-databeets.databeets.xyz`) and a value. Add it at the registrar, wait until `dig +short TXT _github-pages-challenge-databeets.databeets.xyz` shows it, then press Verify. Verifying stops anyone else's repository from claiming the domain.
6. **(owner)** Push, on his explicit word: `git remote add origin https://github.com/databeets/databeets.github.io.git` and `git push -u origin main`.
7. **(owner)** In the repository's settings, under Pages, set the source to "Deploy from a branch", branch `main`, folder `/` (root). The `CNAME` file sets the custom domain; check that `databeets.xyz` is shown there and the DNS check passes.
8. **(owner)** Once the certificate is issued (this can take up to an hour), tick Enforce HTTPS.
9. Check the live page: `https://databeets.xyz/` answers 200; `http://databeets.xyz/` and `https://www.databeets.xyz/` redirect to it; `python3 -I scripts/check.py --live https://databeets.xyz/` passes.

## Repository rules

See `AGENTS.md`: public repository on `github.com/databeets` (commit and push only when the owner asks), nothing personal or from private notes, OpenSpec optional and telemetry off.

## Setup

- Install the OpenSpec CLI, for example with Homebrew: `brew install openspec`.
- Run it with `DO_NOT_TRACK=1 OPENSPEC_TELEMETRY=0 OPENSPEC_NO_UPDATE_CHECK=1` set, or run `openspec config set telemetry.enabled false` once.

## Licence

MIT. See [LICENSE](LICENSE).

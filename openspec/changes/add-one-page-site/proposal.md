# Proposal

## Why

The AI factory has no public description. The owner wants one short page at `databeets.xyz` for now: the parts diagram he drew in Excalidraw and a quick explainer. A first-time visitor should understand in a minute what the factory is, what its parts are, how work moves through it, and what exists today versus what is only planned.

The page is the first public piece of the project, so privacy and honesty are part of the requirement, not polish: nothing personal or job-related, nothing copied from private notes, and a status for every part.

The change is done when the page and its files are in this repository, every check in `scripts/check.py` passes, and the owner has looked at the page locally in light and dark at a phone and a desktop width. Publishing is a separate step on his word.

## What Changes

- One static page, `index.html`, with one stylesheet and its images in `assets/`, served by GitHub Pages exactly as the files are: no generator, no build step, no dependencies. `CNAME` holds `databeets.xyz`; `.nojekyll` is empty.
- The page: what the AI factory is; the parts diagram with a list naming each part in one line; how a card flows through the seven lanes, with Approve and Verify marked as the person's gates; and a status table, as of 27 November 2026: the Kaban server built and checked by black-box checks; the web board and the macOS app in progress; the daemon and dispatcher, the chief of staff, the inlets, the menu bar app and the issue tracker sync planned.
- The diagram is a public copy of the owner's own Excalidraw sketch, with only the labels that refer to his job or his home reworded (listed in `design.md`), rendered to PNG; the `.excalidraw` file is published beside it. The original is not changed.
- The databeets organisation's own logo is the page's mark and icon.
- Privacy as checks: a committed denylist of general patterns, a private list kept on this machine only (git ignores it and the check refuses to run without it), and a scan of every file in the repository, including PNG text chunks and the diagram's labels.
- No request to any other origin, enforced by a content security policy in the page and checked statically and in a browser; no scripts at all.
- Light and dark themes following the system, readable contrast in both, no sideways scrolling from 320 to 2560 pixels.
- `README.md` keeps the publishing runbook: public repository, Pages settings, the organisation's domain verification TXT record, HTTPS, and a no-reply commit identity before the first push. The DNS records already point at GitHub Pages.

Possible later work, not in this change: a multi-page documentation site (a site generator such as Astro Starlight was researched); pages generated from the sibling repositories' specs, the Kaban API description and the design assets; a browsable specs section; a roadmap page; links to the repositories once any is public.

## Capabilities

### New Capabilities

- `one-page-site`: the published page and its files: what it says, the diagram and its text alternative, honest status, privacy, no other origins, no scripts, themes, widths, resolving links, and the custom-domain files.

### Modified Capabilities

None. There are no existing specs.

## Impact

- New files: `index.html`, `assets/` (stylesheet, diagram PNG and Excalidraw source, mark and icons), `CNAME`, `.nojekyll`, `privacy/denylist.txt`, `privacy/allow.txt`, `scripts/check.py`, `scripts/screenshots.sh`; `README.md` and `AGENTS.md` rewritten for the one-page site.
- Local only: `privacy/denylist-private.txt` (ignored by git).
- Tools needed for the checks only: Python 3 and Google Chrome. Nothing is installed.
- No change to the sibling repositories or to the owner's private notes.

## Confirmed at review

The owner reviewed the built page on 27 November 2026 and kept it as built.

1. No author name appears on the page for now; the footer says only "databeets".
2. The four reworded diagram labels (listed in `design.md`) are accepted as written.
3. No licence is stated for now.
4. The page and the diagram may name the third-party products they show: Slack, GitHub, Jira, AWS, Coolify, OpenCode, Claude Code and the macOS Keychain.
5. The diagram keeps "boba MenuApp" and "user /me" as drawn; the page text calls the former "the menu bar app".
6. The diagram's Excalidraw source is offered for download beside the PNG.
7. The databeets organisation's own logo is the page's mark and icon.
8. The page shows no roadmap dates, decision history or names of planned repositories.
9. The page is in English only, with no visitor statistics of any kind.
10. The Kaban server's status is "Built": its first slice passed the Verify gate and was archived on 27 November 2026.
11. The page may say that the factory's process is already used to build Kaban, with the agents started by hand (accepted with the page as built).
12. The owner approved the page as built on 2026-11-28 ("0006 approved"). It will be published later, on his word; until then the repository stays local, with local commits only (his choice: "Commit locally, publish later").
13. Commits carry the owner's usual Git identity, his own name and address, not a no-reply address (his choice on 2026-11-28). The history is made with it from the first commit.
14. Commit messages end with a Claude co-author line and carry no session link (his choice on 2026-11-28).

## Remaining assumptions

None. Publishing itself waits for the owner's word and follows the runbook in `README.md`.

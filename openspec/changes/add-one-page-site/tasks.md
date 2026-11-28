# Tasks

"The check" below means `python3 -I scripts/check.py`, run from the repository root, exiting 0. The page was built in the same pass as this plan, at the owner's request, so the owner can review the real page; each task is ticked only once its verification has been run.

## 1. Files and diagram

- [x] 1.1 Make the public copy of the diagram (`assets/parts.excalidraw`) from the owner's original, rewording only the four labels in design decision 3 and keeping each label's anchor, and render `assets/parts.png` at 1.5 times scale; verify with `PARTS_ORIGINAL=<original> python3 -I scripts/check.py` that only those labels differ, and by looking at the render that no label overflows its box
- [x] 1.2 Copy the organisation's logo, as the mark and icons, into `assets/`, and add `CNAME` (`databeets.xyz`) and an empty `.nojekyll`; verify the check's "Static files" item passes

## 2. The page

- [x] 2.1 Write `index.html` with the introduction, the diagram and its parts list, the lane flow with the two gates, and the status table, all fresh text; verify the check's content, status, diagram and links items pass
- [x] 2.2 Write `assets/site.css` with light and dark colour sets, the stacked table on narrow screens and the wide diagram on large ones; verify the check's themes and width items pass, and look at `scripts/screenshots.sh` output in both themes at 390 and 1440 pixels

## 3. Privacy and origin checks

- [x] 3.1 Add `privacy/denylist.txt`, `privacy/allow.txt` and the git-ignored `privacy/denylist-private.txt`, and the scan in `scripts/check.py`; verify both privacy items pass, and that a copy of the repository with a planted e-mail address, and one with a planted job or home phrase, each fail
- [x] 3.2 Add the content security policy to the page and the static and browser other-origin checks; verify they pass, and that a copy of the page with a stylesheet from another origin fails the static check
- [x] 3.3 Add the JavaScript checks (static, and a browser load with JavaScript off); verify they pass, and that a copy with a `<script>` element fails

## 4. Repository and runbook

- [x] 4.1 Rewrite `README.md` for the one-page site (what is here, preview, checks, the publishing runbook with the DNS already done) and `AGENTS.md` (local only, privacy rules, no build step, OpenSpec telemetry off); verify the check passes over both files and the runbook names every owner-only step
- [x] 4.2 Validate the change with `openspec validate add-one-page-site --strict`; verify it reports the change valid

## 5. Owner review

- [x] 5.1 The owner looks at the page (open `index.html`, or serve the folder) in light and dark, on a phone and a wide screen, and answers the proposal's assumptions; verify every answer is recorded in the proposal ("Confirmed at review", "Remaining assumptions") or applied to the page, the diagram or the check, and the check passes again

## Workflow follow-up

- Publishing, on the owner's word only: `README.md`, "Publishing".
- Archive the change after the page is published and the owner has accepted it.

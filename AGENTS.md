# AGENTS.md

Instructions for AI coding agents working in this repository.

- This repository is local only until the owner says publish. Never add a remote, push, or create a GitHub repository, and never change GitHub or DNS settings. Commit only when the owner asks. Publishing follows the runbook in `README.md`, step by step, on the owner's word.
- Specs first: a change to what the site says or does is written as an OpenSpec change and approved before it is built. Small fixes to wording the owner asked for are the exception.
- This becomes a public website. Privacy rules:
  - No personal names, e-mail addresses, account names, host names, private network addresses or private paths, in pages, assets, file metadata, specs or code.
  - Nothing about the owner's job or the company he works for, and nothing that tells where or for whom a setup is used.
  - Nothing copied from private notes. Public text about the AI factory is written fresh, in general terms. Assets from the sibling repositories (such as the logo) may be used when they contain nothing private.
  - Every statement about a part of the system says honestly whether it is built, in progress or planned, with an as-of date.
  - The page loads nothing from another origin: no CDN, web fonts, analytics, embeds or scripts.
  - Run `python3 -I scripts/check.py` before saying any work is done; it must exit 0. Add a reviewed exception to `privacy/allow.txt` only with a reason, never to hide a real leak.
  - `privacy/denylist-private.txt` holds private terms. Never commit it, print its contents, or copy them anywhere.
- No build step and no dependencies: plain HTML, CSS and image files that GitHub Pages serves as they are.
- OpenSpec telemetry stays off: run every `openspec` command with `DO_NOT_TRACK=1 OPENSPEC_TELEMETRY=0 OPENSPEC_NO_UPDATE_CHECK=1`.

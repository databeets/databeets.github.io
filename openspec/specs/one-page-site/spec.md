# one-page-site Specification

## Purpose

Defines the one public page about the AI factory at `databeets.xyz`: what it tells a first-time visitor, how honestly it reports what exists, and the privacy, origin, theme and layout rules its files keep wherever they are served.

## Requirements

### Requirement: Plain files with no build step
The site SHALL consist of `index.html` at the repository root and the files it uses under `assets/`, served exactly as they are stored. The repository SHALL contain no build configuration or package manifest for the site.

#### Scenario: Files present
- **WHEN** the repository root is listed
- **THEN** `index.html`, `assets/site.css`, `assets/parts.png`, `assets/parts.excalidraw`, `assets/mark.svg`, `assets/favicon.svg`, `assets/favicon-32.png`, `assets/favicon-16.png` and `assets/apple-touch-icon.png` exist

#### Scenario: No build step
- **WHEN** the repository root is listed
- **THEN** none of `package.json`, `_config.yml`, `Gemfile`, `astro.config.mjs` or `mkdocs.yml` exists

#### Scenario: Served from a plain file server
- **GIVEN** the repository root is served by a static HTTP server on `127.0.0.1`
- **WHEN** a browser opens `/`
- **THEN** the page shows the heading `AI factory`, the diagram and the status table with seven rows

### Requirement: Custom domain files
The repository root SHALL contain a file `CNAME` whose only content is `databeets.xyz` (with or without one trailing line break), and an empty file `.nojekyll`.

#### Scenario: CNAME content
- **WHEN** `CNAME` is read
- **THEN** its bytes are `databeets.xyz` or `databeets.xyz` followed by one line feed

#### Scenario: Empty .nojekyll
- **WHEN** `.nojekyll` is read
- **THEN** it exists and is zero bytes long

### Requirement: Explains the factory
The page SHALL have one top-level heading, `AI factory`, followed by an introduction that says signals become cards on a kanban board, that moving a card starts AI agents that plan, build and verify, and that a person decides at explicit gates. It SHALL have the sections `The parts`, `How work flows` and `What exists today`, and stay under 1100 words.

#### Scenario: Introduction
- **WHEN** the page's text is read
- **THEN** it has exactly one top-level heading, `AI factory`, and contains "become cards on a kanban board", "plan, build and verify" and "explicit gates"

#### Scenario: Sections
- **WHEN** the page's second-level headings are read
- **THEN** they include `The parts`, `How work flows` and `What exists today`

#### Scenario: Short
- **WHEN** the words of the page's text are counted
- **THEN** there are fewer than 1100

### Requirement: Work flow and gates
The section `How work flows` SHALL explain pluggable per-board workflows and list the software-factory example lanes Backlog/Inbox, Propose, Approve, Implement, Verify, Land, Archive and Needs input in that order, each with one or two sentences on what happens there, and SHALL mark Approve and Verify, and only those, as the person's gates.

#### Scenario: Lanes in order
- **WHEN** the lane names in `How work flows` are read in document order
- **THEN** they are Backlog/Inbox, Propose, Approve, Implement, Verify, Land, Archive, Needs input

#### Scenario: Two gates
- **WHEN** the gate markers are read
- **THEN** exactly two lanes carry the marker `your gate`: Approve and Verify

### Requirement: Honest status
The section `What exists today` SHALL carry an as-of date and a table with one row per part, each with exactly one status label whose text is `Built`, `In progress`, `In design` or `Planned`. The rows SHALL be, in order: Kaban server (Built), Kaban web board (Built), Kaban app for macOS (Built), Dispatcher (kaban-dispatcher) (Built), Chief of staff (Amy) (In design), Inlets (Planned), Issue tracker sync (Planned).

#### Scenario: Statuses as of 1 December 2026
- **WHEN** the status table is read
- **THEN** it has the seven rows above, in that order, each with the stated label and no other label

#### Scenario: Dated
- **WHEN** the page's text is read
- **THEN** the status note in the introduction and the status section each name a date in the form `1 December 2026`

#### Scenario: Label text matches its kind
- **WHEN** each status label is read
- **THEN** its visible text is exactly `Built`, `In progress`, `In design` or `Planned`, and it is drawn in that status's colour, so the status does not depend on colour alone

### Requirement: Parts diagram with a text alternative
The page SHALL show the parts diagram `assets/parts.png` once, with a descriptive alternative text and a reference to a list on the page that names every part of the diagram in one line each. The diagram SHALL link to its full-size image, and the page SHALL link to the diagram's Excalidraw source.

#### Scenario: Text alternative
- **WHEN** the diagram image is inspected
- **THEN** its `alt` text is at least 20 characters and its `aria-describedby` names the list of parts, which has at least ten items

#### Scenario: Full size
- **WHEN** the visitor activates the diagram or the link `Open the diagram full size`
- **THEN** the browser opens `assets/parts.png` at its full resolution

#### Scenario: Source
- **WHEN** the visitor activates the link `Excalidraw source`
- **THEN** the browser downloads `assets/parts.excalidraw`, a file that opens in Excalidraw

#### Scenario: Every image has an alternative
- **WHEN** every image on the page is inspected
- **THEN** each has an `alt` attribute, empty only for the decorative mark (the organisation's logo) next to the organisation name

### Requirement: Public diagram without private wording
The published diagram SHALL be a copy of the owner's sketch in which only the labels that refer to his job or his home are reworded, as listed in `design.md`, with every other element unchanged. Neither the `.excalidraw` file nor its rendering SHALL contain such wording.

#### Scenario: Labels scanned
- **WHEN** the text labels of `assets/parts.excalidraw` are scanned with both denylists
- **THEN** no entry matches

#### Scenario: Only the listed labels differ
- **GIVEN** the owner's original sketch on this machine
- **WHEN** it is compared with `assets/parts.excalidraw` element by element
- **THEN** only the four labels listed in `design.md` differ, and only in their text and the position and width that follow from it; the embedded images and the scene settings are identical

### Requirement: Privacy scan
Every file in the repository, apart from the denylists themselves, SHALL contain no match for any entry of the committed denylist `privacy/denylist.txt` or of the private denylist, except matches listed with a reason in `privacy/allow.txt` and the standard copyright holder line of the root `LICENSE` file against the private denylist. The scan SHALL read text files, the text chunks of PNG files and the diagram's labels, and SHALL fail on a file it cannot read.

#### Scenario: Clean repository
- **WHEN** `python3 -I scripts/check.py` runs
- **THEN** both privacy checks pass

#### Scenario: Planted e-mail address
- **GIVEN** a copy of the repository whose page contains `someone@example.org`
- **WHEN** the check runs on that copy
- **THEN** the committed-denylist check fails and names `index.html` and the line

#### Scenario: Job and home wording
- **GIVEN** a copy of the repository whose page contains "at home" or "homelab"
- **WHEN** the check runs on that copy
- **THEN** the committed-denylist check fails

#### Scenario: Private terms not printed
- **GIVEN** a file that matches an entry of the private denylist
- **WHEN** the check runs
- **THEN** it fails naming the file, the line and the entry's number, without printing the entry or the matched text

### Requirement: Private denylist stays private
The private denylist `privacy/denylist-private.txt` SHALL be ignored by git and never tracked, and the privacy check SHALL fail when the file is missing.

#### Scenario: Ignored
- **WHEN** `git check-ignore privacy/denylist-private.txt` runs
- **THEN** it reports the file as ignored, and `git ls-files` does not list it

#### Scenario: Missing list
- **GIVEN** a copy of the repository without `privacy/denylist-private.txt`
- **WHEN** the check runs on that copy
- **THEN** the private-denylist check fails and says the file is missing

### Requirement: No request to another origin
Loading the page SHALL make no request to any origin other than the page's own: no fonts, stylesheets, scripts, images, frames or other resources from elsewhere. The page SHALL declare a content security policy that allows nothing but its own images and stylesheet. Its images SHALL reference nothing outside themselves.

#### Scenario: Static references
- **WHEN** every URL in the page's attributes, its stylesheet and its SVG images is read
- **THEN** none is absolute or protocol-relative, and the page has a `Content-Security-Policy` with `default-src 'none'` that names no other origin

#### Scenario: Browser load
- **GIVEN** the repository is served on `127.0.0.1`
- **WHEN** a browser loads the page in the light and in the dark theme while recording network requests
- **THEN** every request the page starts goes to that address, and the diagram is among them

#### Scenario: Planted font
- **GIVEN** a copy of the page with a stylesheet link to another origin
- **WHEN** the check runs on that copy
- **THEN** the static other-origin check fails and names the link

### Requirement: No JavaScript
The page SHALL contain no scripts, no event-handler attributes and no `javascript:` URLs, and SHALL show all of its content with JavaScript turned off.

#### Scenario: No scripts
- **WHEN** the page's markup is read
- **THEN** there is no `script` element, no attribute starting with `on` and no `javascript:` URL

#### Scenario: JavaScript off
- **GIVEN** a browser with JavaScript turned off
- **WHEN** it loads the page from `127.0.0.1`
- **THEN** the stylesheet, the mark and the diagram load and the page renders

### Requirement: Light and dark themes
The page SHALL follow the system's light or dark setting, with no control of its own, and every text and label colour pair SHALL have a contrast ratio of at least 4.5:1 in both themes. The diagram SHALL keep its white background in both.

#### Scenario: Dark system setting
- **GIVEN** a browser whose colour scheme is dark
- **WHEN** it shows the page
- **THEN** the page background is dark and the text light, and the diagram sits on a white panel

#### Scenario: Contrast
- **WHEN** the colours for body text, secondary text, links, the status note, the three status labels and the gate marker are measured in each theme
- **THEN** each pair has a contrast ratio of at least 4.5:1

### Requirement: Readable at every width
The page SHALL be readable from 320 to 2560 pixels wide without scrolling sideways, with text set in a column no wider than about 46 characters' ems and the diagram as wide as the screen allows.

#### Scenario: Phone width
- **GIVEN** a viewport 320 or 390 pixels wide
- **WHEN** the page is shown
- **THEN** its content is no wider than the viewport, the status table shows each part's name, label and note stacked, and the diagram spans the column

#### Scenario: Wide screen
- **GIVEN** a viewport 1440 or 2560 pixels wide
- **WHEN** the page is shown
- **THEN** its content is no wider than the viewport, the text column is centred, and the diagram is wider than the text column

### Requirement: Links and references resolve
Every relative URL in the page and its stylesheet SHALL resolve to a file in the repository, every fragment link to an element on the page, and every `aria-describedby` and `aria-labelledby` reference to an element's id.

#### Scenario: Resolve
- **WHEN** the links check runs
- **THEN** it passes, with no reference left unresolved

#### Scenario: Broken link
- **GIVEN** a copy of the page whose diagram link points to `assets/missing.png`
- **WHEN** the check runs on that copy
- **THEN** the links check fails and names that URL

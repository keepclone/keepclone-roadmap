# Take the status sentence out of ADR-0027's built_note

# Abstract

`ADR-0027`'s `built_note` still says no shell shows the core's copy
notice yet, naming `F099` and `F100`, while `F115` shows it on mobile.

# Context

`doc/adr/0027-fork-detection-and-resolution.md:8-11` ends its
`built_note` with "no shell shows the core's notice yet (F099, F100)".
`F115` (done) draws the notice and the copy review in
`mobile/lib/sync/copy_review_screen.dart`.

The maintainer ruled on 2026-09-23 that an ADR records the target, not
the transition: a status sentence is **removed, not reworded**, with no
Revisions entry and no new `revised` date. `doc/adr/00-RULES.md` says
`built_note` names the part that is not built; the board says where the
work stands.

Open: whether `built: partial` still names a missing part once the
clause goes (the rest of the note says what *is* built), and if so which.

# Goal

`ADR-0027`'s front matter says nothing the board already tracks.

# Acceptance Criteria

- The clause and its two task ids are gone from `built_note`; `revised`
  and the Revisions section are unchanged.
- `built_note` names what is not built, or `built` is re-judged.
- `cairn adr check` is clean.

# Evidence

- `doc/adr/0027-fork-detection-and-resolution.md:6-13`
- `F115` (done) - the shell that shows the notice
- the maintainer's ruling of 2026-09-23 on ADR status prose

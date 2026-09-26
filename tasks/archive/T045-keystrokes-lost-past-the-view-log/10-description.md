# Pin that a pull moves an open note's view by one, however much it carries

# Abstract

The view log keeps 64 unseen changes per open note, and an edit named
against a view older than that is refused and the field repainted. The
fear this task was filed on — a pull landing a device's whole backlog
under an open editor overflows it mid-word — does not hold: an entry
is one per import per text, not one per remote change, and a pass is
one import. Pin that, and say in the bound's own words what it counts
and what reaching it takes.

# Context

```yaml
the bound:
  core/crates/keepclone-core/src/application/view_log.rs:26
    const KEPT: usize = 64; absorb (:81-91) pops the front past it,
    holds (:70) is false once pruned past, and editor.rs:151 and :233
    answer Failure::ViewOutOfDate with nothing written
what an entry is:
  core/crates/keepclone-document/src/loro/document.rs:735-761
    the watch records one TextChange per text container per Loro event
  loro-internal 1.16.0 src/loro.rs:608-712 (core/Cargo.lock:1657)
    an import computes one diff, old version to new, and applies it as
    one InternalDocDiff: one event, each container once, however many
    commits the bytes carry
  core/crates/keepclone-core/src/account/notes.rs:488-519
    refresh_open_note imports the pass's delta into the session once
  core/doc/architecture/application-api.md, "An offset is counted in
    the view the operation names": "one per import that moved an offset"
so a pass adds at most:
  one body entry, one title entry, and one for a repair the session
  writes on its own — three
what reaching 64 takes:
  at least 22 passes, each moving this note's text, with no reconcile
  completing between them; at the five-second cadence
  (application-api.md:906) that is 110 s at best and 320 s for
  body-only remote typing. The shell reads the note on every
  NoteChanged in the first gap between keystrokes
  (mobile/doc/architecture/editor.md, "A late answer may not rewind
  the field"); an edit is 11-17 ms against a keystroke gap of tens to
  hundreds
```

What the refusal costs when it does come is larger than first written:
every keystroke after the first refused one names the same stale view
and is refused too, and the repaint drops all of them — everything
typed until the reconcile lands, not one word. That belongs next to the
bound, because the bound's reach is what keeps it unreachable.

The acceptance criteria below are the first half of what this task was
filed as — "counted, not guessed". The count answers the second half:
no bound change, no composition hold, no shell change.

# Goal

The next reader of the bound knows what it counts, what reaching it
takes and what it costs, and a test fails if a pull ever starts
counting against it per remote change.

# Acceptance Criteria

- A document test: one import carrying many commits to both texts
  reports one change per text.
- A facade test: one pass carrying more remote changes than the log
  keeps moves the note's view by one, and an edit named against the
  drawn view is applied where it was typed, not refused.
- `KEPT`'s comment and the bound's paragraph in
  `core/doc/architecture/application-api.md` (not `document.md`, which
  does not describe the log) say what an entry is, what reaching the
  bound takes, and that past it everything typed between the refusal
  and the next read is repainted away.
- No non-test source line changes except comments; `mobile/` is
  untouched.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- `B041`'s `50-result.md` Follow-up — the concern as first written
- `core/crates/keepclone-core/src/application/view_log.rs:26`, `:69-91`
- `core/crates/keepclone-core/src/application/editor.rs:151`, `:233`,
  `:345-352`
- `core/crates/keepclone-core/src/account/notes.rs:488-519`
- `core/crates/keepclone-document/src/loro/document.rs:735-761`
- loro-internal 1.16.0 `src/loro.rs:608-712`
- `core/crates/keepclone-core/tests/application_view.rs:592` — the
  existing refusal test reaches the bound with 65 separate passes, not
  one pass of 65 changes
- `mobile/lib/notes/editor/open_note_editor.dart:699-760` — the
  reconcile, which runs with nothing in flight and discards a read the
  typing overtook

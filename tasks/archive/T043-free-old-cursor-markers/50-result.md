# Result — T043

Branch `refactor/T043-free-old-cursor-markers`, tip
`f3c63e772092d5f25574d0256dc15eb943802897`, one commit on 1080c0f9.
Rebased from c9c78988 over B044 and B043; one conflict, in
`tests/application_editor.rs`, where both sides' test sections were kept.

Under a lead: the lead set `in-progress`, runs `roady task review` and
commits the store. The commit in the worked repository was made here,
with the lead's permission.

## Commit

```text
refactor(editor): keep one held caret per open note, not one per keystroke

The shell holds the caret on every keystroke and caret move and only
ever resolves its newest token, but the core kept every anchor until
the note closed: about 130 bytes a hold, 1.3 MB per 10,000, measured.
A hold now replaces the note's previous one, as an edit's answer
already did; a refused hold replaces nothing. No message changes
shape; the binding is regenerated for two doc comments.

Closes T043
```

## Summary

The core keeps one held caret per open note. A successful `HoldCaret`
drops the note's previous held anchor before it records the new token,
in a per-note map beside the existing one for the answered caret. The
two kinds never replace each other. A refused hold drops nothing.
`CloseNote` and `Start` clear the new map as they clear `answered`.
The shell does not change; only two doc comments do.

Measured first (plan phase 1): 10,000 holds on one open note grew
resident memory by 1,232-1,352 KB (126-138 B per hold), against a bar
of 64 KB. After the change: 0 KB, two runs each.

## Acceptance Criteria

```yaml
a superseded anchor is let go, decided with a measurement:
  evidence: >
    what_held_carets_keep_while_a_note_stays_open (new, ignored,
    release): kept 1352 KB / 1232 KB before, 0 KB / 0 KB after on
    c9c78988 and 0 KB on the rebased tip; the control (each hold
    resolved at once) 0 KB in all five runs.
    The decision (the session drops the previous hold) is V1; the
    figure is twenty times the bar.
the reconcile and remote-edit paths still resolve; B041's rules
untouched:
  evidence: >
    a_caret_held_across_a_remote_insertion_lands_where_it_should,
    ..._at_it_stays_before_it (application_editor.rs) and the
    application_view.rs caret tests pass unchanged. held_offset,
    caret_tie, view_log.rs and the document crate's anchor/resolve
    are not in the diff.
a core test drives a thousand holds and asserts what is retained:
  evidence: >
    a_thousand_holds_on_one_open_note_keep_only_the_newest asserts
    carets_held() is the answered caret plus one, every superseded
    token NoSuchAnchor, the newest resolves. On the old hold it fails:
    "left: 1001, right: 2".
cargo test, and flutter test if the shell changes:
  evidence: >
    cargo test --no-fail-fast on the rebased tip: 1752 passed, 0
    failed, 58 ignored. The shell's logic does not change (one doc
    comment); fvm flutter test: 2072 passed; the binding package's
    test: 19 passed.
```

The other four new tests pass on the old code as well, because they
guard rules the old code kept trivially. Each was run against a
mutant that breaks its rule, and each failed (`40-log.md`).

## Changes

```yaml
core/crates/keepclone-core/src/application/editor.rs:
  Editors.newest_held, Editors::hold_newest; hold_caret uses it;
  close_note and close_every_editor clear it; Application::carets_held
  (a test-read count, no message, as note_rows_decoded is); the module,
  Editors, hold_caret and resolve_caret docs
core/crates/keepclone-core/src/application/messages.rs:
  doc comments of Command::HoldCaret and Failure::NoSuchAnchor (V4)
mobile/packages/keepclone_core/lib/src/rust/.../messages.dart:
  regenerated; those two doc comments only
core/crates/keepclone-core/tests/application_editor.rs:
  five tests, "one held caret per note"
core/crates/keepclone-core/tests/keystroke_over_a_session.rs:
  the ignored measurement arm (V8) and the module doc listing it
core/doc/architecture/application-api.md:
  "A hold replaces the note's previous one", with the figures; the SD
doc/toolbox.md:
  the keystroke_over_a_session row lists the arm; "Eight
  measurements" was already stale at ten and says eleven
mobile/doc/architecture/editor.md, mobile/lib/core/core_editor.dart:
  the cost paragraph and holdCaret's doc: one held caret per note
```

New tests:

- `a_thousand_holds_on_one_open_note_keep_only_the_newest`
- `a_hold_on_one_note_leaves_another_open_notes_caret_resolvable`
- `a_hold_leaves_the_caret_the_last_edit_answered`
- `an_edit_leaves_the_held_caret_resolvable`
- `a_refused_hold_leaves_the_previous_caret_resolvable`
- `what_held_carets_keep_while_a_note_stays_open` (ignored, the
  measurement)

## Tests

All on the rebased tip f3c63e77:

```yaml
core:
  cargo fmt --check: clean
  cargo clippy --all-targets -- -D warnings: clean
  cargo test --no-fail-fast: 1752 passed, 0 failed, 58 ignored
  measurement row, the new arm only, release: kept 0 KB, resolved 0 KB
binding:
  flutter_rust_bridge_codegen generate: against main, messages.dart
    differs by the two doc comments only; frb_generated.rs and
    frb_generated.dart unchanged; after the rebase it changed 0 lines
  a second regeneration: every md5 identical, 0 lines changed
  cargo build -p keepclone-flutter: ok
  mobile/packages/keepclone_core fvm flutter test: 19 passed
mobile:
  fvm dart format .: 0 changed
  fvm flutter analyze: no issues
  fvm flutter test: 2072 passed
repository:
  cairn arch check: clean
not run:
  the measurement row's other ten arms: nothing they time changed
  no device run (none asked for)
```

## Documentation

Updated: `application-api.md` (the rule, why, and the figures),
`doc/toolbox.md`'s measurement row, the shell's `editor.md` and
`core_editor.dart`. ADR-0043 r5 still holds and is untouched.
`document.md` D14 says what an anchor is, which did not change.

## Follow-up

None.

## Noticed

- `resolve_caret` removes a token before it checks the note, so a
  token handed back under another note's id is spent by the refusal.
  No shell does that; left as it was.
- `application-api.md:1008` says "Every hold kept costs about 130 bytes each": "every" and "each" together (reviewer's nit, not changed after the review).

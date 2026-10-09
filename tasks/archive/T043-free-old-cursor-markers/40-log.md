# Log — T043

## Preparation

- The fork in the meta (a release command, or the session dropping a
  superseded anchor) closed on reading: the core already keeps the
  caret an edit answers one per open note (`drop_answered`), and the
  shell already keeps only its newest token. The hold mirrors that; no
  message changes shape.
- A doc comment on `messages.rs` is copied into the generated Dart
  (`messages.dart` under `mobile/packages/keepclone_core`), so keeping
  `HoldCaret`'s and `NoSuchAnchor`'s docs true costs a regeneration.
  `D040` is the backlog task about warning of this.
- The memory cost was estimated from the code at about 180 bytes per
  held anchor (arithmetic in `30-plan.md`); the measurement in phase 1
  confirms it with the existing `keystroke_over_a_session` file.
- The acceptance criteria were left as written: they already allow
  either fork and ask for the measurement.

## Execution

Branch `refactor/T043-free-old-cursor-markers`, cut from c9c78988 in
the lead's slot. The lead set `in-progress`; it runs `roady task
review` and commits the store.

Assumptions in `30-plan.md`, checked against c9c78988:

- `Editors.held` written only by `hold`, emptied only by
  `resolve_caret`, `drop_answered`, `close_note`,
  `close_every_editor`: held. A grep of `keepclone-core/src` finds
  those five sites and no other.
- No test holds two carets on one note and resolves the older one:
  held. `application_editor.rs` holds one per test;
  `application_view.rs` resolves each hold at once
  (`caret_held_at`, both copies); `session.rs` sends one hold.
- No shell code or fake relies on an older token: held. Every
  `mobile/test` use answers `ResolveCaret` from a fake; no core runs
  there.
- `HoldCaret` sent by no Rust or JS outside `keepclone-core`: held.
  No hit under `core/bindings/wasm` or `core/playground`.
- `messages.rs` in `rust_input`: held
  (`keepclone-core::application::messages` in
  `flutter_rust_bridge.yaml`).

Phase 1, before the change (release, host, `--test-threads=1`):

```text
resident memory over 10000 HoldCaret on one open note
                    run 1                 run 2
  resolved at once  0 KB     0.0 B/hold   0 KB     0.0 B/hold
  kept              1352 KB  138.4 B/hold 1232 KB  126.2 B/hold
```

About 1.3 MB per 10,000 holds, twenty times the 64 KB bar: phase 2
goes ahead. The estimate of 180 B was high by a quarter; the
allocator packs the 48-byte value and the two heap chunks tighter
than the arithmetic assumed. The resolved control reads 0 KB both
times, so the growth is the kept anchors and not the host.

Phase 2:

- The plan's first test asks to "show what is retained, not only
  refusals". The held map is private to the editor module, so
  `Application::carets_held` was added beside the existing
  `note_rows_decoded`, which sets the precedent: a public count a test
  reads, no message, not in `api.rs` (frb's `rust_input` names only
  `crate::api` and `messages`, so the binding does not see it).
- The new tests that pass on the old code too (the per-note, the
  held-against-answered and the refused-hold ones) were each run
  against a mutant that breaks the rule they guard; each failed:
  a replacement keyed on one slot for every note fails
  `a_hold_on_one_note_leaves_another_open_notes_caret_resolvable`;
  held and answered sharing `answered` fails
  `a_hold_leaves_the_caret_the_last_edit_answered` and
  `an_edit_leaves_the_held_caret_resolvable`; dropping the previous
  hold before the anchor is taken fails
  `a_refused_hold_leaves_the_previous_caret_resolvable`.
- `doc/toolbox.md` said "Eight measurements" for a row that already
  listed ten; it says eleven now, the new one included.

Phase 3, after the change (same command, two runs): kept 0 KB,
resolved at once 0 KB, both runs.

- The plan put the before/after figure "beside 'An anchor never leaves
  the core'". That is a bold paragraph, not a heading, so the toolbox
  link and the shell doc point at the section, "The editor session".

Committed on the branch as c6f2afb6, under the lead's permission.

Rebased onto 1080c0f9 (B044, B043) at the lead's word; tip
f3c63e772092d5f25574d0256dc15eb943802897. One conflict:
`tests/application_editor.rs`, B043's "which marks are on" section
against this task's "one held caret per note" section at the same
place; both kept whole, B043's first. `messages.rs` and the generated
`messages.dart` merged on their own; a regeneration then changed 0
lines, and so did a second one. B043's
`asking_which_marks_are_on_changes_nothing` asserts `next_anchor ==
first_anchor + 1`, which still holds: a hold replaces the previous
anchor, but the token counter still counts up.

- 2026-10-09 lead: review round 1 at f3c63e77 (rebased onto 1080c0f9 over B043; one conflict at a test insertion point, both sections kept whole), exit accept, 0 blocking findings, 1 nit (in the result's Noticed), no RFC; the reviewer ran every probe itself and wrote nothing in the store. Reviewed in slot agent3 detached at the tip. `Application::carets_held()` as test-only surface beside `note_rows_decoded()` is accepted as such. Accepted at f3c63e77; main at 1080c0f9.

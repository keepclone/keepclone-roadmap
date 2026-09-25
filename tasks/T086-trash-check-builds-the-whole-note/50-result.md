# Result — T086

## Commit

```text
fix(notes): read the trash stamp alone before a keystroke

The check that refuses a write into a trashed note ran before every
Edit, Undo, Redo and meta or label write, and built the whole Note
(title, every line, labels, pictures, every meta key) to read one
register: about 100 µs per keystroke on a 200-line open note. It now
reads the one register through Account::note_meta, under 1 µs, and
refuses exactly as before.

Closes T086
```

## Summary

`stands_in_the_trash` no longer builds a `Note`. A new
`Account::note_meta(note_id, key)` answers one register from where
`Account::note` reads: the open session's document
(`Document::meta`, one map lookup), or the stored row for a closed
note, which is not opened. The check counts a note as trashed when
`TrashedAt` holds an integer, `Standing::of`'s rule. What it decides
does not change: the same commands, the same `NoteInTrash`, the same
order, and a failed read still decides nothing.

Where to look: `note_meta`'s open arm (it must read the session, not
the row; `a_tick_that_moves_nothing_decodes_the_open_note_not_at_all`
holds that) and the `Integer(_)` pattern (held by reading only; no
command writes a non-integer stamp).

## Changes

```yaml
core/crates/keepclone-core/src/account/notes.rs:
  new pub fn note_meta beside note(); expects, returns and throws
  documented
core/crates/keepclone-core/src/application/notes.rs:
  stands_in_the_trash reads note_meta(TrashedAt); a doc comment says
  why one register and whose rule the Integer match is. The Standing
  import stays (delete_forever uses it)
core/crates/keepclone-core/tests/application_editor.rs:
  a_write_is_refused_exactly_when_the_note_reads_as_trashed, with its
  helpers: an edit in eight states (never trashed, trashed here open,
  restored open, trashed here closed, restored closed, trashed again,
  trash pulled while open, restore pulled while open) is refused for
  the trash exactly when the note read says trashed; a closed live
  note still answers NoteNotOpen
```

## Tests

- `cd core && cargo fmt --check`: clean.
- `cd core && cargo clippy --all-targets -- -D warnings`: clean.
- `cd core && cargo test`: 1201 passed, 0 failed, 46 ignored. No
  existing test edited.
- Mutations: V1 (skip the check), V2 (`CreatedAt`), V3 (`Archived`)
  red, the new test among the failures each time. V4 (open arm reads
  the row) is red too, through `application_sync.rs`'s row counter;
  the plan expected green, and its Veto table is corrected. V5
  (`Ok(Some(_))`) green, as expected.
- Release measurement (`keystroke_over_a_session`, host), before at
  2b7ba28 twice and after once: A0's Edit at N=0 893-934 µs before,
  844 µs after; at N=1600 1088-1189 before, 1110 after. A's Edit at N=0
  5616-6280 before, 5576 after; at N=1600 6347 before (the other run
  was a load spike), 5976 after. The saving is not the ~200 µs the
  task quoted: that figure is the facade's `Command::Note`, while the
  check paid `Account::note` alone, measured in a scratch run at
  98-114 µs against 0.4 µs for `note_meta`. About 10% of A0's Edit,
  inside the host's ±30% band; `40-log.md` has the table.
- No device step: the phone reaches this through the same `Edit`.

## Documentation

None changed. `core/doc/architecture/application-api.md`'s trash
paragraph stays true as written. The plan's V4 row was corrected in
`30-plan.md`.

## Follow-up

- `a_tick_costs_the_same_late_in_a_session` (keystroke_over_a_session,
  a debug-build timing ratio in every `cargo test`) failed once on the
  base under a load average of 11 and passed on every rerun. A guard
  that trips on a shared host's load is a candidate finding.

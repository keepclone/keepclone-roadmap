# F126 — log

## Baseline (before the first edit)

Branch `feat/F126-the-trash-empties-itself`, cut from `ff4cfbc8`.

```yaml
cargo test --no-fail-fast:   1391 passed, 0 failed, 53 ignored
application_trash_sweep at the base (tests written first, no change):
  9 red:  past the window, boundary, pictures, open note, exit flush,
          window shortened, purged elsewhere, two devices, unreadable window
  9 green (claims the base already holds: inside the window, unreachable,
          503, restored, deleted by hand once, non-positive windows, a
          restore elsewhere, decodes nothing)
gate greps at the base: "another unit's" hit views.rs:134 and
  application-api.md:451, as the plan expected; the boundary diff empty
```

## What the plan did not foresee

- **The unreadable window cannot be reached through a pass.** With the
  settings record's bytes spoiled, the pass is refused before its end
  by the other readers of that record (the seal's cadence read:
  "the bytes are neither a delta nor a checkpoint of a note"), so an
  application-level test passes whether or not the sweep falls back.
  The claim moved to a unit test in `account/notes.rs` that calls
  `sweep_trash` directly over a file a second connection spoils, with
  a control test that the same arrangement, readable, sweeps.
- **The open note is read before it is skipped.** `CheckedWrite::notes`
  lists an open note by reading it (the kept copy while it describes
  the row, a decode otherwise; `reading` borrows immutably, so the
  copy is neither dropped nor refilled). Skipping it *before* the read,
  as the plan's last Risk put it, needs a walk that leaves open notes
  out, which is a surface change in `keepclone-sync` — not taken
  (Boundaries). The tick guard
  (`a_tick_that_moves_nothing_decodes_the_open_note_not_at_all`) stays
  green, so the read costs no decode on the tick.
- **A present but non-integer `trash_window_days` reads as the week**
  in the sweep too: `Settings::trash_window_days` answers the default
  for absent and wrong-typed alike, and the plan named that reader for
  V5. No device writes a non-integer there; recorded as a finding.
- `SECONDS_A_DAY` moved from `application/notes.rs` into
  `account/notes.rs` beside `trash_window_start`, the one cutoff the
  view, `TrashDueUnder` and the sweep now share (Strategy 3). The
  cutoff saturates rather than overflows: a window read off a settings
  record may be any integer another device wrote.

## Done gate

See `50-result.md` for the counts. `cargo fmt` reformatted four lines
of the new test file and one `use` order in `account.rs`; nothing else.

The pre-commit hook's slice check printed ten "no import goes through
any of its via" notices, all in slices this change does not touch; it
did not block.

Tip of the branch: `7c3850b6` (`763538b9` the code and tests,
`7c3850b6` the doc with `Closes F126`), on base `ff4cfbc8`.

## Review round 1 (on 7c3850b6)

A fresh reviewer, read-only, in an isolated worktree at `7c3850b6`.

```yaml
gate, rerun:
  cargo fmt --check:                          clean
  cargo clippy --all-targets -- -D warnings:  clean
  cargo test --no-fail-fast:                  1410 passed, 0 failed, 53 ignored
  application_trash_sweep x20:                20 x 17 passed
boundaries:
  diff --stat sync, messages.rs, bindings, mobile, doc/adr,
    doc/architecture/deletion.md:             empty
  "another unit's":                           nothing
  history narration in the added lines:       none
  shared cutoff: saturating arithmetic gives the old answer for every
    window the view can hold (u32 days * 86400 cannot overflow i64), so
    admits, TrashDueUnder and the view tests are unmoved
```

### Interleavings walked

| # | Interleaving (SD on paper) | Holds? |
|---|---|---|
| 1 | Last pull page, then a push call out; a Restore or a keystroke lands while the push is parked; the push is answered, `Ended(Completed)`, sweep | yes: the sweep is not a step of its own, it runs in the same dispatch as the step that ended the pass (`&mut self`, nothing is served between). A command landing during the parked push commits first; the sweep's own transaction reads the restored stamp (cleared) and leaves the note; a keystroke touches only an open note, which is skipped |
| 2 | A note open in the editor (the trash's read-only editor opens a core session too: `core_editor.dart` `openNote`) past the window | skipped; `CheckedWrite::notes` reads it (kept copy while it describes the row, `reading` borrows immutably), the view drops it at the pass's reprojection, the editor stays; the first completed pass after `CloseNote` sweeps it. The shell sees nothing but the trash list without it |
| 3 | A restore pulled in the same pass whose end sweeps | yes: the pull clears `trashed_at` before `record_ended`; boundary `< start` against `admits`' `>= start`, same function, same clock read inside one dispatch (`a_restore_made_elsewhere_while_away_survives_the_return` is this case) |
| 4 | Sweep at pass N's end, background, restore pushed elsewhere, pass N+1 step 3 DELETE before the pull | purged; no new kind of window beyond `DeleteForever`'s (tombstone, then DELETE before the next pull). The window is open in the foreground too — from pass N's last pull page to pass N+1's step 3, the push and ~5 s — a background only stretches it; result finding 1 says "across a background", which understates it slightly |
| 5 | Window: absent = 7; unreadable = nothing; non-positive = nothing; shortened elsewhere, not yet pulled | absent/unreadable/non-positive hold; a shortening not yet arrived sweeps on the longer local window (keeps more: safe); a lengthening not yet arrived is result finding 2. The spoiled-file unit test is sound: it tests the sweep's reading, not rusqlite (the control sweeps, `spoiled == 1` is asserted, and both the fall-back-to-7 and the propagate-the-error mutants go red) |
| 6 | Exit flush; Unreachable; 503; engine refusal; `Account::sync_pass` | none sweeps: only `record_ended` calls `sweep_trash`, the flush goes through `sync.rs` `flush`, a refusal through `record_refused` |
| 7 | Swept note's pictures | queued by `tombstone` in the sweep's transaction; the blob and record DELETEs go at the next pass |
| 8 | Two devices sweep the same note | laptop sweeps, phone sweeps, laptop DELETE (200, purge), phone DELETE (200 from the fake, forgotten); nothing held, no notice |
| 9 | **A restore this device holds in the quarantine** (ADR-0024: a row it cannot open, e.g. written under a key epoch it does not have yet) | **no — defect D1 below** |

### Mutations

| Mutation | Caught by |
|---|---|
| sweep on every outcome | `a_pass_that_cannot_reach_the_server_sweeps_nothing`, `a_pass_the_server_turns_away_sweeps_nothing` |
| sweep before the refresh-failed check (sweeps on a pass whose refresh failed) | nothing (harmless: open notes are skipped anyway; order untested) |
| drop the open-note skip | `an_open_note_past_the_window_waits_until_it_is_closed` |
| boundary `<=` | `a_note_exactly_at_the_window_stays_and_a_second_later_goes` |
| sweep on the exit flush (`sync.rs` `flush`) | `the_exit_flush_sweeps_nothing_and_the_next_pass_does` |
| unreadable window = 7 days | `account::notes::tests::a_settings_record_that_will_not_read_sweeps_nothing` |
| skip the picture deletes (`checked.rs` `tombstone`) | `a_swept_notes_pictures_are_deleted_from_the_account` (and `application_transfer`'s delete-forever test) |
| sweep in two transactions (read, then `engine.delete_record` each) | nothing — structural (ADR-0038 r8); nothing can interleave inside one `&mut self` dispatch, as for `DeleteForever` |
| second DELETE refused not forgotten (`pass.rs`) | nothing in keepclone-core; the fake answers a repeated purge 200, so the path is not reached |

### Defects

**D1 — the sweep purges a restore this device holds in the quarantine.**
`core/crates/keepclone-core/src/account/notes.rs:810-816` walks every
note and filters only open ones. A note whose newer row sits in the
quarantine (ADR-0024: "this device's state of it lacks something the
account has"; `compact_idle_notes` and the gate skip such a record for
that reason) still reads trashed here, so the sweep tombstones it and
the next pass's step 3 DELETEs it — the account's restored note, with
whatever was written after the restore, is gone on every device with no
copy. Not a race: once the restore is quarantined the sweep is certain
within the window. Proven with a throwaway test (not committed), red 20
of 20, green with the sweep disabled:

```text
phone trashes a note, syncs; a device with a newer key epoch pulls it,
restores it (set_note_meta TrashedAt None), pushes; phone syncs
(HeldRows: 1 quarantined); clock + 7 days; phone syncs twice; the newer
device passes.
With the sweep: server rows [deleted], newer device holds nothing.
Without it:     server rows [live, live], newer device holds the note.
```

It breaks the criterion "a restore another device made while it was
away survives its return", and the `record_ended` doc (record.rs:180)
and application-api.md:469 claim it holds.

**D2 — a wrong-typed window sweeps on the week, and the docs say it
sweeps nothing.** `sweep_window_days` (notes.rs:843-848) goes through
`Settings::trash_window_days`, which answers 7 for a present non-integer
value; notes.rs:839-840 and application-api.md:480-481 say a window
"that is not a positive number of days sweeps nothing", and the task's
criterion says the same. The log records it as a finding; the doc is
confidently wrong about it. No writer produces one today.

### Doc nits

- Result finding 1: the gap is pass N's last pull to pass N+1's step 3
  whatever the lifecycle; "across a background" names only its long
  form.
- application-api.md:452-454 still says flatly that anything unreadable
  "is the shipped week"; the sweep paragraph below qualifies it. A
  "for the view" in the first sentence would save a reader the
  contradiction.
- `two_devices_sweeping_one_note_leave_it_gone_with_no_copy` asserts the
  end state only; that each device sent its DELETE and owes none after
  is not asserted (the criterion's "answered and forgotten").

### Verdict

**accept after fixes**, smallest first:

1. D2 — either make the docs true (notes.rs:839-840,
   application-api.md:480-481: a non-integer reads as the week, as the
   view's does) or read the value through a `chosen_…`-style accessor
   that tells absent from wrong-typed and sweep nothing on the latter.
   The second matches the criterion; the first is a one-line change.
2. D1 — leave out of the sweep every note with a row in the quarantine
   (and, while a quarantined row's record is unknown, sweep nothing).
   The `CheckedWrite` surface has no quarantine read, so this crosses
   the plan's `keepclone-sync` boundary: a read-only
   `CheckedWrite::is_quarantined(record_id)` (store.rs already has it),
   or the core reading the quarantined ids through the existing status
   surface before the `checked_write` (outside the one transaction, but
   the quarantine only changes in a pass step). The lead's call; the
   test above belongs in `application_trash_sweep.rs` either way.

### Findings to file

- `DeleteForever` has D1's shape (a DELETE over a record this device
  holds a quarantined row of), user-initiated rather than unattended;
  the record-delete stage has no gate like the push's.
- T090 (review) counts every private temp-database helper; F126 adds
  one more, `AFile` in `account/notes.rs`'s tests (it does remove its
  file on drop), which T090's sweep should fold in or know about.

## Round 2 (on 2786915c)

Rebased onto `eb105d44` (B063, T090) and folded into one commit,
`2786915c`, with the `Closes F126` footer. `AFile` stays as it is
(the lead's call: a `src/` unit test cannot reach T090's guard
cleanly; T103 covers the binding's copy).

```yaml
D2 (wrong-typed window):
  Settings::stored_trash_window_days in keepclone-document tells
  absent (None) from a value that is not a number of days (Some(None));
  the sweep reads it and sweeps nothing on the latter. Test:
  a_window_stored_as_text_sweeps_nothing.
D1 (quarantined restore):
  deviation, the lead's: the plan's no-keepclone-sync boundary is
  widened by one read-only method, CheckedWrite::is_quarantined
  (over store::is_quarantined), so the check stays inside the sweep's
  one transaction (ADR-0038 r8). Nothing else in keepclone-sync.
  The sweep leaves out every note with a quarantined row. Test: the
  reviewer's probe, as a_restore_this_device_holds_in_the_quarantine_
  is_not_swept, now also asserting no DELETE and the note live on the
  account.
  "Sweep nothing while a quarantined row's record is unknown" has no
  case to act on: sync_quarantine.record_id is NOT NULL and every held
  row names its record (apply.rs holds the wire's record id), so the
  per-record exclusion is total. The record a held row's *type* is
  unknown for is still excluded by its id.
  Its one analogue that does occur was taken with the same surface: a
  quarantined row of the settings record (a window this device cannot
  read yet, result finding 2's quarantine case) sweeps nothing. Test:
  a_window_this_device_holds_in_the_quarantine_sweeps_nothing. This is
  mine, not the reviewer's; it only ever sweeps less.
two devices: each device's first pass after its sweep sends one DELETE,
  and the pass after that sends none (deletes_in_a_pass).
doc nits: application-api.md "For the view, …" on the fall back; the
  quarantine bullet; result finding 1 names the foreground gap.
red at 7c3850b6 (the new test file in a scratch worktree there):
  exactly the three new tests, each on its own claim (the probe on
  its DELETE count: 1); green at 2786915c.
gate at 2786915c:
  cargo fmt --check:                          clean
  cargo clippy --all-targets -- -D warnings:  0 warnings
  cargo test --no-fail-fast:                  1417 passed, 0 failed,
                                              53 ignored (88 binaries)
  application_trash_sweep x20:                20 x 20 passed
  boundary diff from eb105d44: only keepclone-sync/src/checked.rs (+7)
```

Tip of the branch: `2786915c`, on base `eb105d44`.

## Review round 2 (on 2786915c)

The round-1 reviewer, in the same isolated worktree, detached at
`2786915c`.

```yaml
gate, rerun (every .rs touched, main-checkout target):
  cargo fmt --check:                          clean
  cargo clippy --all-targets -- -D warnings:  clean
  cargo test --no-fail-fast:                  1417 passed, 0 failed, 53 ignored
  application_trash_sweep x20:                20 x 20 passed
boundaries (diff eb105d44..2786915c):
  sync, messages.rs, bindings, mobile, doc/adr, deletion.md:
    only keepclone-sync/src/checked.rs, +7
  history narration in the added lines:       none
```

### The widened surface

`CheckedWrite::is_quarantined` is `store::is_quarantined(self.db, …)`,
one `SELECT EXISTS … FROM sync_quarantine`: read-only, on the checked
write's own connection, so inside the sweep's `BEGIN IMMEDIATE` with the
window read, the walk and the deletes (ADR-0038 r8 holds). It is asked
only for a note already due (after the open and stamp checks), so a pass
that sweeps nothing asks it once, for the settings record.

### The quarantined settings record

Sound, and it only sweeps less. A held settings row may be exactly the
lengthened window (result finding 2's quarantine case), and this device
cannot tell. The cost: while the settings record holds a quarantined row
— of any key, not only the window — this device sweeps nothing, which
can last until the app or keyring catches up; the other devices still
sweep and their tombstones reach it. That is the right side to err on
for an irreversible act. Its test completes the pass (`sync` panics on
a refusal), so it is not vacuous.

### Mutations

| Mutation | Caught by |
|---|---|
| leave out the note quarantine check | `a_restore_this_device_holds_in_the_quarantine_is_not_swept` (red; green at the tip 20 of 20) |
| leave out the settings quarantine check | `a_window_this_device_holds_in_the_quarantine_sweeps_nothing` |
| D2: a wrong-typed window read as 7 days | `a_window_stored_as_text_sweeps_nothing` |

The round-1 probe is the named test, extended with no DELETE and the
note live on the account. The "unknown record" case round 1 asked for
has none to act on (`sync_quarantine.record_id` is NOT NULL): agreed.

### Docs

True, say why, no narration: `sweep_trash`, `sweep_window_days`,
`stored_trash_window_days`, `is_quarantined`, `record_ended`, and
application-api.md's quarantine bullet and "For the view" sentence.

One nit: `core/doc/architecture/application-api.md:454` runs past 80
characters ("…reads it strictly. A note hidden by a bad read is a note
the user believes is"): the paragraph was not reflowed after the edit.

### Verdict

**accept** — with the one-line reflow of application-api.md:452-455
folded in before merge; nothing else outstanding.


Accepted at 818122d7: the lead reflowed one paragraph of application-api.md (line 454) and amended it into the commit; nothing else changed since 2786915c.

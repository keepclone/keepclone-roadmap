# Log — B090

## Baseline

Branch cut from 42181a1 (main after B089; the plan was grounded at
c8a1578). The gate there, sources touched, the main checkout's target:
`cargo fmt --check` clean, `cargo clippy --all-targets -- -D warnings`
clean, `cargo test` 955 passed, 0 failed, 39 ignored.

## The lead's flip of the sweep scope

The plan's default, "sweep every stored note on any received row", was
flipped by the lead before execution: the sweep reads every note only
when a pull changed the purged set (a labels record arrived that purges
an id not purged before); otherwise it reads only the notes the pass
received. 30-plan.md's Strategy, Open-to-veto row, Files and Risks were
corrected to say so.

What the flip needed, and how it is built:

- **The purged set** is every labels entry whose chain ends at a purge
  (`purged_among` over `entries()`' keys), read before the engine runs
  and after. A read that fails before the run counts as a purge
  arriving (every note), since the snapshot is only a narrowing. An
  alias write that lands a chain on an existing purge grows the set, so
  the alias case takes the every-note path.
- **The received notes** did not exist: the engine only counted rows.
  A `received_records` set beside `reset_records`, filled in
  `apply_page` for each applied row and drained by
  `take_received_records`, is a sync-crate change the plan's Files did
  not list; the plan had rejected "an engine received-ids set" for the
  wider sweep, and the flip is exactly what makes it necessary. The
  account intersects it with the note ids (a row walk, no decode).
- **The sweep runs after a refresh that succeeded** (`and_then` in
  `refresh_after`), so it never strips a session a failed refresh left
  on a discarded document. Its error is reported like the refresh's:
  the engine's error first.

Risks adjusted: the plan's self-healing sentence ("a sweep missed by a
failed pass or a kill is redone by the next pass that receives
anything") rested on the wider sweep and no longer holds. A purge that
arrives is what needs the every-note sweep; a note arriving with a
purged id is caught by the received-notes check. What is left: a strip
lost after its pull is not redone for a note no later pull brings —
only where every device holding both missed its strip. document.md's
trap and `refresh_after`'s doc say the same.

## Load-bearing tests and their mutations

`tests/application_purge.rs` (new; application.rs is 2600 lines), two
devices through `Command`. At 42181a1 (the five sources swapped back by
`git show`) five were red; the unknown-id and convergence tests pass
there, as they should, and are pinned by their mutations. Each mutation
below was applied alone, the test run, the source restored:

| Test | Mutation | Result |
| --- | --- | --- |
| `a_label_added_while_another_device_purges_it_ends_on_neither_note` | `refresh_after`: `self.strip_purged_after_pull(purged_before.as_ref())` → `{ let _ = &purged_before; Ok(()) }` | red: the laptop's note keeps "work" beside "home" |
| `an_undo_concurrent_with_a_purge_is_stripped_off_the_open_note` | in `strip_purged_after_pull`, before `strip_notes`: `note_ids` filtered to `!self.open_notes.contains_key(id)` (the open-session branch of the sweep) | red: "the note as the pull left it" keeps "work" |
| `a_purge_that_never_saw_an_alias_takes_the_alias_off_its_notes_too` | document crate `ends_at_purge`: `matches!(self.chain_end(id), …)` → `matches!(self.entry(id), Some(LabelEntry::Purged))` | red: the purger keeps the alias |
| `a_label_not_yet_pulled_here_stays_on_a_note_a_pull_brought` | `purged_among`: `.filter(\|id\| self.ends_at_purge(id))` → `.filter(\|id\| self.resolve(id).is_none())` | red: the unknown id stripped |
| `a_pair_that_has_converged_on_the_strip_sends_nothing_more` | stored branch of `strip_notes`: every key taken off and the live ids added back, the note always pushed | red: a row was sent (newest seq moved) |
| `adding_a_label_this_device_purged_writes_nothing` | `set_note_label`: `if carried && …` → `if false && carried && …` | red: the add wrote the id |
| `an_editor_adding_a_label_this_device_purged_writes_nothing` | `edit_note`: `if self.adds_a_purged_label(…)` → `if false && …` | red: answered changed |

**The plan's convergence mutation cannot turn the test red.** "The
sweep writes a note even when nothing was stripped" (`… .changed ||
true`) left it green: the engine stores an unchanged document as no
edit, so no row is sealed. The property holds by two things at once —
the sweep writes only what it stripped, and the engine absorbs a
no-op — and the mutation that shows the test can fail is one that
changes a note with nothing to strip (the rewrite above, which is
ADR-0018's rejected normalise-on-save done by the sweep). Two test
changes came out of that: the measure is the server's newest `seq`,
not the log's length (a checkpoint drops the rows behind it, and the
rewrite mutation ping-ponged a row every pass with the length flat),
and the fixture's note carries a live label, "home", so a rewrite has
something to put back and every test also asserts the strip took only
the purged id.

The mutation run is scripted in the scratchpad (`B090-mutate.py`, one
mutation per name, restores the file in `finally`).

## The sweep reads no note when no purge arrived and none was received

Pinned at the call site. No decode counter covered reads (the engine's
`documents_decoded` counts write-path rebuilds only), so the account
counts what the strip reads, `Account::notes_read_after_pulls` (public,
as `documents_decoded` is), and
`a_pass_reads_the_notes_it_received_and_then_none` compares it across
two passes (below). `sweep()`'s four unit tests pin the scope function
itself (no purge → `Nothing`; purges unchanged → `Received`; a purge
added, or the before-read failed → `Every`). An earlier temporary probe
in the convergence test agreed: the converged passes read no note.

## Review: four branches survived, closed with tests

The review found four branches no test pinned. Each now has a test,
red under the mutation named:

| Test | Mutation | Result |
| --- | --- | --- |
| `the_purger_strips_a_key_it_pulls_on_a_note_it_received` (the laptop pushes its key and passes no more; the phone's received-notes check is the only strip) | `Sweep::Received => Vec::new()` | red: the phone's note keeps "work" |
| `a_key_pulled_onto_an_open_note_is_off_its_session_and_its_next_write` | `refresh_after` runs the strip, then `refresh_open_notes` | red: the session after the pass holds "work" |
| `adding_an_alias_of_a_purged_label_writes_nothing` | `label_ends_at_purge` reads `entry(label_id) == Some(Purged)` | red: the alias written |
| `a_pass_reads_the_notes_it_received_and_then_none` | the before-set dropped in `sync_pass` (`.filter(\|_\| false)`) | red: the receiving pass read 2 notes, not 1 |
| same | `take_received_records` returns a clone (never drained) | red: the quiet pass read 1, not 0 |
| same | `Sweep::Received => Vec::new()` | red: read 0, not 1 |

`a_purge_no_note_carries_is_pulled_and_writes_nothing` pins the other
half of the scope: the pull that brings a purge reads every note (2)
and no row is sent after it.

## `received` counts rows

The first version of `apply_page` counted distinct records per page
into `PassMoved::received`, whose doc says rows. The count is rows
again, with the record set collected beside it, and `apply_page` says
which tally is which. A row the quarantine held and `retry_quarantine`
imports later is in neither; that residual is a known limit in the
trap's table and in `take_received_records`' doc.

## Other notes

- `purge_label` shares the note loop (`strip_notes`, `note_edits`); its
  writes are unchanged: labels record first, stored notes, open notes,
  one cutting write. B082's purge and undo tests pass unchanged.
- The add guard on `set_note_label` answers `Ok` before the note is
  looked up, so a purged label added to a note that does not exist
  answers `Done` rather than `NoSuchNote`. The editor path checks the
  session first and still answers `NoteNotOpen`.
- ADR-0018's "Intake stays dumb" paragraph was the one the change
  touched most: the strip runs right after intake. The body says why it
  is not that: a write of its own, after what arrived is stored, sent
  like any edit. ADR-0013 (a label deletion rewrites notes) and ADR-0039
  (the add-wins set) were re-read; their reasoning holds unchanged.
  `cairn adr check`: no findings.

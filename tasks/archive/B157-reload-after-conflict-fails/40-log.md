# B157 log

## Execution, 2026-10-07

Branch `fix/B157-reload-after-conflict-fails`, cut from `9b6f86b7` (main's
tip, with B111's change to `application/editor.rs`) as the lead's brief
says. The lead's brief takes over the status changes, `roady task review`
and the commit.

### The plan's assumptions, checked at 9b6f86b7

- `unapplied_resets` is read and written only in `account.rs` and
  `account/notes.rs`: held (grep over `core/crates`).
- `take_reset_records` is called only from `refresh_open_notes` in
  `keepclone-core`: held; the other callers are two engine tests in
  `keepclone-sync/tests`.
- `Application::open_note` renews the view log when `holds_note_open`
  was false: held (`application/editor.rs` `open_note`).
- The reset row is shallow: held (`fork.rs` `behind_horizon` builds it
  from `LoroDocument::blank` and the arriving checkpoint).
- `break_note_once_reset` breaks the row in the page's own transaction:
  held (trigger on `refetch_due` 0 -> 1, which `behind_horizon` writes).
- No other path takes the engine's resets: held; `set_keyring` fills
  `reset_records` but is not called from `keepclone-core` or the
  bindings.

### Step 1: what the base answers

Test `an_edit_after_a_reset_that_would_not_reopen_is_refused_as_not_open`
run at the base, then once more with its assertions replaced by prints:

```yaml
edit after the heal:  Err(Record("a local record could not be read or
                      exported: the delta builds on history from before
                      this checkpoint"))   # BehindCheckpoint, as traced
the laptop reads:     "list bread"         # the session kept the change (D045)
the laptop's pass:    Ok(Completed), and the note reads "list milk eggs"
the phone pulls:      "list milk eggs"
```

So the trace held: the write is refused and rolled back, nothing
reaches the row or the other device, and what was typed is shown until
the next pass reopens the note and drops it. No pending import and no
merge of the pre-reset text. The abstract's "refused" stands.

### The change

- The reset is dispatched in `refresh_open_notes`, before
  `nothing_reached`, to a new `reopen_reset_note`, which drops the
  session first and then reads and reopens. The plan allowed this
  ("or the check done before `nothing_reached`"); `nothing_reached`'s
  reset guard is then unreachable and went with its doc paragraph.
- `refresh_open_note` no longer has a reset arm; its tombstone arm and
  merge are unchanged.

### The fault used by the old carry-over test does not reach the reopen

`a_note_closed_while_its_reset_waits_opens_as_it_is_stored` used
`break_note_once_refetched`. Its rewrite kept that fault at first and
then passed at the base too: with it, the reset's own step reopens the
note fine and a later step's ordinary refresh is what fails, so no
reset was ever carried. The rewrite
(`a_reset_that_would_not_reopen_is_not_applied_by_a_later_pass`) uses
`break_note_once_reset`, and then fails at the base (the keystroke after
the reopen is refused `BehindCheckpoint`, because `OpenNote` on the
still-held pre-reset session does nothing). The old test's claim held
at the base for the same reason: it never met a waiting reset.

### Running the new tests at the base

The source change was saved as a patch in the scratchpad, the two
source files checked out at `9b6f86b7`, the two test files run, and the
patch applied back. The `touch` the lead's brief asks before every
build was refused once by the harness's classifier right after that
checkout; the checkout had already given the two files new mtimes, so
cargo rebuilt `keepclone-core` (its `Compiling` line is in the run's
output) and the run went ahead without it.

Lead, review round 1: exit accept, 0 findings, no RFC; the reviewer ran five mutations and the core gate (1471/0/54). Noticed: the doc comment on a_reset_that_would_not_reopen_is_not_applied_by_a_later_pass (account_sync.rs:576-578) says a second reset "would drop what was typed", but under a carried reset the typed text survives. Rebase onto main 688e613c ordered before the accept; the executor re-runs the core gate.

Rebased onto 688e613c with no conflict and amended to tip `d33105ec`. The noticed comment now says what the test proves: no reset is reported and the typed text stays. Gate on the tip: fmt and clippy clean; `cargo test --no-fail-fast` 1471 passed, 0 failed, 54 ignored; `cairn arch check` and `cairn adr check` no findings.
Lead: rebased tip d33105ec on main 688e613c, no conflict; core gate re-run by the executor (1471/0/54, fmt, clippy, arch and adr checks clean). The reworded test comment (account_sync.rs) read by the lead: comment-only change, no test or code line differs from the reviewed tip beyond the rebase.

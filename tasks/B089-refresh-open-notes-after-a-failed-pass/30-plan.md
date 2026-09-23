# B089 plan: announce what a failed pass pulled

## Analysis (at `b48d854`)

- `Account::{bootstrap, sync_pass, flush_on_exit}` (`account.rs:264-283`)
  `?` the engine before `refresh_open_notes` (`account/notes.rs:402`),
  which imports into each session, re-opens a reset note, closes a purged
  one and marks what moved (`changed_open_notes`).
- `Application::pass` (`application.rs:238`) and `shell_lifecycle`
  (`application/sync.rs:206`) return no events on `Err`; `flushed()`
  (`sync.rs:222`) is views, notes, status. `changed_notes` also resets
  the view log of a re-opened note (`forget_reset_views`).
- Only `Err` endings skip the refresh (description's table); every
  `Break` (offline, 5xx, 429, 401, 426) already returns `Ok` and raises.

## Strategy (default, open to veto)

Account: run the engine, then refresh whatever it answered; report the
engine's error first, the refresh's second. Application: on a refused
pass or flush, reply `Refused` and raise what a flush raises: views,
open notes, status, through one helper shared with `flushed()`. No
`record_pass` on `Err` (activity trap). No message or binding change.

Rejected: hold the marks for the next pass (the filer's alternative): a
reset note keeps accepting old views for up to a pass, and a failure that
repeats (a 4xx the server keeps giving) never announces at all. Moving
the refresh into `keepclone-sync` or changing `pass.rs`'s `?`: the engine
knows no sessions. A new `Reply` carrying events: a message change.

## Open to veto

| fork | default |
|---|---|
| refused pass announces its pull | yes: views, notes, status |
| notices on a refused pass | none; the ledger keeps them for the next |
| `bootstrap` gets the same refresh | yes, same helper |
| error when both engine and refresh fail | engine's; refresh's retried next pass |
| status on a refused pass | restated only; `last_attempt_failed` untouched |

## Files

- `core/crates/keepclone-core/src/account.rs`: the three passes;
  `…/src/application.rs`: `pass`'s `Err` arm.
- `…/src/application/sync.rs`: flush `Refused` arm; shared helper.
- `…/tests/application_sync.rs` (and `application_view.rs` for reset).
- `core/doc/architecture/application-api.md` "The events": `NoteChanged`
  entry; the flush paragraph's refused-pass sentence.

## Checklist

- [ ] Baseline: gate below green; the tests below written and seen red.
- [ ] Account: refresh after every engine answer, errors ordered.
- [ ] Application: `pass` and flush `Err` arms raise the shared events;
      `application-api.md` says so (`sync.md` needs no change).
- [ ] Rewrite B086's `an_edit_a_refused_pass_did_not_announce` and
      `a_flush_announces_what_a_refused_pass_left_unannounced` to the new
      claim (the flush after it announces nothing again); keep
      `coming_back_to_the_foreground_announces_no_open_note` true.
- [ ] Gate; mutations below each turn a test red.

## Load-bearing tests (red first; mutation to repeat)

| claim | mutation |
|---|---|
| refused pass after a pull that moved an open note: `NoteChanged{Remote}` between views and status; note reads the pull | restore the `?` in `sync_pass` |
| the reply is still `Refused` | return the refresh's `Ok` |
| refused pass after a pulled reset: next edit naming the old view is `ViewOutOfDate` | skip `changed_notes` in the `Err` arm |
| refused flush after its pull announces the note | restore the flush's empty `Refused` arm |
| pull that failed applied nothing: no `NoteChanged` | mark every open note |
| next successful pass does not announce it again | re-mark in the next pass |
| refused pass enters no activity | call `record_pass` on `Err` |

## Boundaries

- Core only: the files above. Not `keepclone-sync` (`pass.rs`, `http.rs`
  unchanged), not `messages.rs`, not `bindings/`, not `mobile/`.
- Unchanged: `refresh_open_notes`' body, `transfer_pass`'s marks,
  `record_pass`, `last_outcome`, `SyncState`.
- `session.rs`'s signed-out drop (F131) unchanged: a pass `Err` never
  carries `Failure::SignedOut`.
- F142 (`LabelsChanged`, ready) lands its compare in the shared helper
  if it goes second; this task adds no labels event.

## Definition of done

Shared target, beside the slot; touch the edited sources first:

```sh
cd core && touch crates/keepclone-core/src/account.rs \
  crates/keepclone-core/src/application.rs
cd core && CARGO_TARGET_DIR={keepclone}/keepclone/core/target cargo fmt --check
cd core && CARGO_TARGET_DIR={keepclone}/keepclone/core/target cargo clippy --all-targets -- -D warnings
cd core && CARGO_TARGET_DIR={keepclone}/keepclone/core/target cargo test
git status --porcelain core/bindings/flutter mobile/packages   # nothing
```

## Risks

- Order drift or a masked pass error: the order and `Refused` tests.

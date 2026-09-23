# Plan — B093

## Analysis

`refresh_open_notes` (`account/notes.rs:419-447` at eade356) drains the
engine's resets (`engine.rs:704`), walks the open notes in id order, and
a `?` on read, export, import or write drops every reset not yet handled.
Only `read_note` fails on a reset note. `refresh_after` (`account.rs:
315-327`, after every pass, bootstrap, flush) and `application-api.md`
("A pass or flush refused after its pull…") say the resets are lost.

## Implementation Strategy

Refresh every open note on its own; lose no reset:
- the account keeps resets it could not apply in a field of its own;
  each refresh handles the engine's new resets plus those
- a note whose refresh fails keeps its reset and the walk goes on; a
  handled reset leaves the set; ids no session holds are dropped
- the refresh answers the first failure in id order, `Ok` when none
- `close_note` drops a kept reset: reopened, the note is read fresh,
  and a stale reset would make the editor drop counts that are valid

Rejected: a per-note take (a `keepclone-sync` API for a facade
concern); put back and stop at the first failure (every later open
note stays on its old text until the next pass).

## Open to veto

| Default | Alternative |
| --- | --- |
| walk every note, report the first failure | stop, put back the rest |
| kept resets in an `Account` field | an engine put-back API |
| `close_note` drops a kept reset | keep it to the next refresh |
| strip stays skipped when any note failed (B089) | strip those refreshed |
| test support below | a fault-injecting `Storage` |

Test support: a device over a database file, and a second connection
(`keepclone_storage::rusqlite`) that flips the note's
`sync_records.record_type` so `read_note` answers `TypeMismatch` — before
the pass for a note nothing arrives for, through a trigger the pull's own
write fires for a reset note — and flips it back to heal. Inside the
task. Risk: the flip also holds the pull's refetch of that note; test 2's
text assertion shows the heal lets the next pass apply it.

## Files to Modify

- `src/account/notes.rs` (refresh, doc, `close_note`), `src/account.rs`
  (the field; `refresh_after`'s doc made true)
- `core/doc/architecture/application-api.md` — the same paragraph
- `tests/account_sync.rs` and `tests/support/` — the device over a file

## Task Checklist

- [ ] Baseline green; test support; the tests below, each red first
- [ ] Refresh and `close_note` reshaped; docs say what a failure leaves
- [ ] Done gate green; each mutation below turns its test red

## Load-bearing tests (claim — mutation that turns it red)
The failing note has the lower id, so the old loop stops before the other.

1. Two open notes a pull resets, the first's refresh fails: the second
   is re-opened and named by `take_reset_open_notes` on this pass —
   *restore the `?` that leaves the loop*.
2. Healed, the next refresh re-opens the first (its text is the
   account's) and names it — *drop a failing note's reset*.
3. The pass answers the refresh's failure — *swallow it, answer `Ok`*.
4. A refresh failing on no note leaves no reset: the next pass re-opens
   and names nothing — *keep every reset*.
5. A note closed while its reset is kept, opened again, is not named by
   the next refresh — *leave `close_note` alone*.

## Boundaries

- core only, the files above: no sync, storage, document or binding
  source, no message, no shell
- `take_reset_records` keeps its drain-all contract; `refresh_after`
  keeps its error order and the strip's `and_then`

## Definition of done

Shared target, beside the slot; touch the edited sources first:
```sh
cd core && touch crates/keepclone-core/src/account{.rs,/notes.rs}
cd core && CARGO_TARGET_DIR={keepclone}/keepclone/core/target cargo fmt --check
cd core && CARGO_TARGET_DIR={keepclone}/keepclone/core/target cargo clippy --all-targets -- -D warnings
cd core && CARGO_TARGET_DIR={keepclone}/keepclone/core/target cargo test
grep -n "took from the engine" core/doc/architecture/application-api.md core/crates/keepclone-core/src/account.rs   # nothing
git status --porcelain core/bindings/flutter mobile/packages   # nothing
```

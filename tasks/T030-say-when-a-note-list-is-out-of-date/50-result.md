# Result

## Commit

Committed on `fix/T030-say-when-a-note-list-is-out-of-date` as
`641e4086`, from base `7d57e193`:

```text
fix(notes): say so when a note list could not be brought up to date

Closes T030
```

## Steps the lead's brief took over

```yaml
status changes: the lead ran `roady task start`; no `roady task` status
                command was run here and nothing was committed in the
                store. The lead commits 40-log.md and 50-result.md.
commit:         committed on the task branch with the lead's permission,
                in the project's format; not pushed; no message proposed.
escalation:     to the lead; no signal raised. ADR-0032 not touched.
```

## Summary

A view whose update fails now says so through its own pair of messages.
`follow` raises one `ViewChanged` over every card the view held when a
current view fails, nothing when a failed view fails again, and one over
the whole view (the larger of the lengths before and after) at the
first update that succeeds after a failure. `ViewCount` and
`ViewWindow` go through a new `readable`: on a failed view it walks
every note first, answers normally on success (and trims the change
table, as `OpenView` does), and refuses with `refusal(error)` on
failure. A current view's path is untouched. The shell needed no
change: its existing refusal path shows the panel and its existing
range and retry paths bring the list back.

## Acceptance Criteria

| Criterion | Evidence | Fails without the change |
| --- | --- | --- |
| A failing update raises one `ViewChanged` naming every card held | `an_update_that_fails_a_view_says_so_once_and_its_reads_refuse`: each of nine views raised exactly `[(0, held)]`; a second failing write raised `[]`. `an_empty_view_whose_update_fails_still_says_so`: `[(0, 0)]` | On base `7d57e193` source: both fail, `left: []` |
| Reads refuse while the walk fails; answer the whole current view once it succeeds | Same first test: `ViewCount` and `ViewWindow` answer `Refused { Internal }` for every view. `a_read_after_the_repair_answers_the_failed_view_whole`: after the row is put back, a read with no write in between equals a fresh view, the colour written while failed included | Base: the read-after-repair test fails (`Manual Notes`, the old cards) |
| First successful update after a failure names the whole view | `the_first_update_after_the_repair_names_the_whole_view` (a command; the trash view, where no card moved, raises `(0, 1)`) and `a_pass_after_the_repair_names_the_whole_view` (a record pass) | Base: both fail (`Some((0, 3))`, `Some((3, 4))`: positional diffs) |
| A view that has not failed raises what it raises today | The seven existing `application_view_follows.rs` tests pass unchanged, with `Watched::check`'s exact-range assertion; the two recovery tests end with a further `watched.send` under that assertion | The existing tests are the regression guard; they passed on base too, by design |
| In the app, the panel shows and the list comes back on the next change or Try again | `open_notes_view_test.dart`, "a list that could not be brought up to date says so, and comes back on the next change or on Try again": a refused read after a `ViewChanged` sets `trouble` refused with `Failure_Internal`; a later range and `retry()` each clear it and draw 3 cards | This test pins existing shell behaviour (V6: no shell change); it passes on base. What is new is that the core now sends the event and the refusal, shown by the core rows above |
| Docs say what happens; the "fails in the caller's hands" sentence is gone | `reproject`'s doc comment, the three `messages.rs` comments, and `application-api.md` ("The projection, and how a range is computed": pseudo-code and paragraphs; "What a reprojection costs": the read-time walk). `grep -rn "in the caller's hands" core/` finds nothing; `grep -n T030 core/doc/architecture/application-api.md` finds nothing | Both greps hit on base |

## Changes

```yaml
core/crates/keepclone-core/src/application.rs:
  follow: the two transitions (fail of a current view, first success
    after a failure); reproject's doc comment; view_count and
    view_window take &mut self through `readable`, which retries the
    walk on a failed view and refuses on failure.
core/crates/keepclone-core/src/application/messages.rs:
  doc comments on ViewCount, ViewWindow, ViewChanged only.
core/crates/keepclone-core/tests/application_view_follows.rs:
  the old V7 test replaced by five tests over a `Broken` fixture
  (damage, fail, repair); module doc names the exception to the
  exact-range oracle.
core/doc/architecture/application-api.md: as above.
mobile/packages/keepclone_core/lib/src/rust/third_party/keepclone_core/application/messages.dart:
  generated; doc lines only.
mobile/test/notes/list/open_notes_view_test.dart: one test.
```

## Tests

```yaml
core:
  cargo fmt --check: clean
  cargo clippy --all-targets -- -D warnings: clean (after returning a
    Failure, not a Reply, from `readable`: clippy's large Err variant)
  cargo test: exit 0; 1711 passed, 0 failed, 57 ignored
bindings:
  flutter_rust_bridge_codegen generate: one file changed, doc lines
    only; the second run's hashes of all nine generated files equal
    the first's; mobile/.fvmrc unchanged
mobile:
  fvm dart format .: 0 changed
  fvm flutter analyze: No issues found
  fvm flutter test: All tests passed (+1989)
root:
  cairn arch check: no findings
not run: the measurement rows ("What a reprojection costs") — a current
  view's path did not change; no device check (plan names none).
```

## Documentation

Updated: `application-api.md` (projection section, cost section),
`reproject`'s doc comment, the three message doc comments and through
them the generated Dart. Left alone: `views.rs`'s doc on `current`
(still true), the mobile docs (no shell change), `D036`/`D040`.

## Follow-up

None filed. Noticed: the brief's branch slug differed from the task
directory's; the directory's was used.

# Noticed
- The change-table trim after a successful retry read is pinned by no test; it only affects cost, like open_view's trim (reviewer, nit).
- application-api.md lines 72-73: the command block lists ViewCount and ViewWindow with no refusal; a read of a failed view can now refuse (the block already left out NoSuchView; reviewer, nit).

Tip after the lead's rebase onto 12fc8927: `69dc4fa2` (the same change as 641e4086).

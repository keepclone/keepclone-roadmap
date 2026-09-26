# Log — B138

## Baseline at 63f37ef

```text
cd mobile && fvm flutter analyze   No issues found! (ran in 13.3s)
cd mobile && fvm flutter test      01:09 +1524: All tests passed!
grep -rn hasUndeliveredWork mobile/lib            (no hit)
grep -n "outbound != null" sync_screen.dart       136: if (outbound != null) ...
```

The core baseline was not run first: both warm cargo targets were in use
by other executors, so the lead ordered the core test run last (it pins,
it does not fix, so a base run buys nothing a green run on the branch
does not).

## Red at the base (shell tests written before the fix)

```text
sync_words_test: an edit no pass has sealed yet is said to be waiting, with no number [E]
  Expected: 'Changes made here have not reached the server yet.'
  Actual: 'Nothing is waiting to go out.'
sync_words_test: a picture still owed is said to be waiting too, whatever the flag beside it says [E]
  Expected: 'Changes made here have not reached the server yet.'
  Actual: <null>
sync_screen_test: an edit typed offline, which no pass has sealed yet is said to be waiting, and nothing is not [E]
  Found 0 widgets with text "Changes made here have not reached the ...
sync_screen_test: an edit typed offline, which no pass has sealed yet is said to be waiting above the pictures owed beside it [E]
sync_screen_test: the notes holding a picture ... and the summary says changes are waiting [E]
+51 -5: Some tests failed.
```

B107's V6 test (`outboundImpact` isNull with a picture owed) is
replaced by the picture case above; the B107 screen test that asserted
"nothing is said to be waiting" beside an owed picture now also asserts
the new sentence, and is renamed for it.

## Mutations

- `outboundImpact` reading `queued` only (the `0 when ...` arm
  disabled): the same five tests fail (`+51 -5`).
- The flag dropped, the pictures list kept (`0 when
  notesWithPicturesOwed.isNotEmpty`): the two offline-edit tests fail
  (`+54 -2`) — the flag is what carries an unsealed edit.

Both restored; `git diff` shows only the intended change.

The core test pins, it does not fix, so it was not mutated in core
source (a boundary); it is not vacuous: its last step reaches the
server and the flag clears, so the edit was one a reachable pass seals.

## Done gate, on the branch

```text
cd mobile && fvm dart format .     Formatted 215 files (0 changed)
cd mobile && fvm flutter analyze   No issues found! (ran in 14.8s)
cd mobile && fvm flutter test      02:03 +1530: All tests passed!   (base 1524: +4 -1 words, +3 screen)
cd core && cargo fmt --check       (no output)
cargo clippy -p keepclone-core --all-targets -- -D warnings
                                   Finished `dev` profile ... in 2m 59s, no warning
cargo test -p keepclone-core --test application_sync
                                   test result: ok. 91 passed; 0 failed
  an_edit_typed_offline_is_in_no_row_and_is_still_owed ... ok
grep hasUndeliveredWork sync_words.dart   70: (doc) / 88: status.hasUndeliveredWork || ...
grep "outbound != null" sync_screen.dart  (no hit)
git diff --stat 63f37ef -- core/crates/*/src   (empty)
```

The core lines ran scoped, as the lead directed, with
`CARGO_TARGET_DIR=<keepclone checkout>/core/target` (no cargo process on
it at the time) after touching every test source under
`core/crates/*/tests/`; the plan's whole `cargo test` and workspace
clippy were not run. No core source changed, so nothing outside
keepclone-core's tests can have moved.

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

## Review round 1 (on 8d8adf1)

The lead widened the task to the headline: healthy and idle with
`queued` 0 and the flag set, `_healthySentence` said "Everything is
synced" above the new line saying changes wait (a typed note closed
online, until the next pass; an idle picture owed). Also: the outbound
line reads the flag alone, which carries owed pictures on its own
(`owes_uploads`, account.rs:344-347), so the "flag dropped, pictures
kept" mutation above no longer describes the rule; the fixture now
defaults the flag from the rows and the owed pictures, so no test pins
a status the core never answers; doc nits.

Headline tests, red before `_healthySentence` changed (it was still the
base's):

```text
sync_words_test: an edit no pass has sealed yet is not called synced [E]
  Expected: 'Changes waiting to be sent'   Actual: 'Everything is synced'
sync_words_test: a picture owed while idle is not called synced either [E]
  Expected: 'Changes waiting to be sent'   Actual: 'Everything is synced'
sync_words_test: a device that never synced is not told nothing waits while something does [E]
  Expected: 'Changes waiting to be sent'   Actual: 'Nothing is waiting to sync'
sync_screen_test: an edit no pass has sealed yet, online and idle, is not called synced above the line saying it waits [E]
+56 -4: Some tests failed.
```

The third case is beyond the lead's two states: before the first sync
the idle sentence is "Nothing is waiting to sync", the same claim over
an unsealed edit, so the flag arm sits before both.

Mutation: the `hasUndeliveredWork` arm of `_healthySentence` disabled —
the same four fail (`+148 -4` over test/sync). Restored.

**ADR-0032 disagrees with the widened headline.** Its 2026-09-16
revision says the undelivered-bytes flag feeds the exit predicate "and
nothing else ... so the icon still settles over a picture that has not
gone up", and its table gives healthy, idle, nothing queued as
"Everything is synced". The headline and tooltip now read the flag, so
over an owed picture (and an unsealed edit) the sentence says "Changes
waiting to be sent" while the glyph, still on `queued`
(`sync_status_action.dart`, a boundary), shows the checked cloud. Not
resolved here: an ADR revision is the maintainer's, and the glyph file
is outside the plan. Escalated in the report.

The old tip's doc commit was folded (soft reset to b461623) so that
`Closes B138` stays on exactly one commit, the new tip.

Gate after round 1:

```text
cd mobile && fvm dart format .     Formatted 215 files (0 changed)
cd mobile && fvm flutter analyze   No issues found! (ran in 4.0s)
cd mobile && fvm flutter test      01:07 +1534: All tests passed!
cd core && cargo fmt --check       (no output)
cargo clippy -p keepclone-core --all-targets -- -D warnings   Finished, no warning
cargo test -p keepclone-core --test application_sync          91 passed; 0 failed
grep hasUndeliveredWork sync_words.dart   :70 doc, :79 outbound, :261 headline
grep -c "outbound != null" sync_screen.dart   0
git diff --stat 63f37ef -- core/crates/*/src mobile/lib/sync/widgets frontend   (empty)
```

## Round 3: the headline arm dropped

The lead's call on the ADR-0032 conflict above: a recorded decision
changes only on the maintainer's word, and code may not contradict it
meanwhile. So `_healthySentence` is the base's again, and its four
tests are gone; everything else from round 1 stays (the line on the
flag alone, the fixture defaults, B107's `offline()` helper, the
picture-owed words test, the doc nits). `sync.md` says the pair
honestly: online and idle with an unsealed edit or an owed picture, the
headline says "Everything is synced" as ADR-0032 records while the line
below says changes wait, and whether the headline should read the flag
is held for the maintainer. The pictures paragraph is back to "Not in
the headline, the badge or the tooltip", which is true again.

The round commits were folded again (soft reset to b461623) into a fix
and a doc commit, the doc one alone carrying `Closes B138`; then, as
the lead asked, rebased by sha onto 2b5d1bd (B145, which edited
sync.md's copy-review section): no conflict, both sides kept.

Gate on the rebased tip 8c3fac5:

```text
cd mobile && fvm dart format .     Formatted 215 files (0 changed)
cd mobile && fvm flutter analyze   No issues found! (ran in 29.2s)
cd mobile && fvm flutter test      01:29 +1533: All tests passed!
cd core && cargo fmt --check       (no output)
cargo clippy -p keepclone-core --all-targets -- -D warnings   Finished, no warning
cargo test -p keepclone-core --test application_sync          91 passed; 0 failed
git diff --stat 2b5d1bd -- core/crates/*/src mobile/lib/sync/widgets frontend   (empty)
```

## Lead, before accept
- The lead rebased the branch onto 114b560 (B143, core only) in agent1: e55736e -> 8c3fac5, no conflict; B143 touched neither mobile/ nor application_sync.rs, so the gate at e55736e stands.

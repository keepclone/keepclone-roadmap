# Log

## Execution, 2026-09-26

Branch `fix/B145-no-keep-both-beside-a-lone-copy`, cut from 63f37ef.
The lead's fork: R1 = A (*Got it*), V1 (the trashed original takes
the same button), V2-V5 as the plan's defaults.

### Baseline at 63f37ef

```text
cd mobile && fvm flutter analyze   No issues found! (ran in 39.6s)
cd mobile && fvm flutter test      01:34 +1524: All tests passed!
grep -rn "keepBothAloneExplanation" mobile/lib mobile/test
  mobile/lib/sync/copy_words.dart:144, copy_review_screen.dart:415,
  copy_notice_test.dart:240 and :264   (4 hits, as the plan expects)
grep -n "the copy alone, and Keep both" mobile/doc/architecture/sync.md
  304, 306                             (2 hits, as expected)
```

### The honest fake broke nothing

`_World._acknowledge` (and `_keepCopy` through it) now refuses
`NoSuchNotice` for a copy `notices` does not hold, as `rows.rs`
`acknowledge_notice` does. `copy_notice_test.dart` stayed 42/42: every
test that presses an acknowledging outcome already seeded its notice,
so no test needed seeding. Committed alone (22ef2b7).

### Red at the base screen

The two constants went into `copy_words.dart` before the tests ran,
with a temporary alias keeping `keepBothAloneExplanation` alive, so the
new tests compiled against the base screen and failed on their
assertions rather than on a missing name. The alias was removed with
the screen change and was never committed. 9 red, 36 green:

```text
its review says the note was deleted and shows the copy alone [E]
  Found 0 widgets with text "Got it"                    (line 133)
its one button ends the notice and nothing else, and leaves without
  a word [E]   Bad state: No element (ensureVisible on "Got it")
a note that is no longer there leaves the copy and one way out [E]
  Found 0 widgets with text "Got it"                    (line 258)
a note in the trash leaves the copy and its one button only, and says
  the note is in the trash [E]   Found 0 widgets "Got it" (line 293)
beside a note in the trash, its one button ends the notice and leaves
  the note where it is [E]   Bad state: No element
a note trashed on another device while the review is open takes both
  keep-ones away [E]   Found 1 widget with text "Keep both" (line 384)
a note deleted for good on another device while the review is open
  leaves the copy and its one button [E]   Found 0 "Got it" (line 399)
a note put in the trash before Keep the copy lands leaves the copy
  alone, with nothing said over it [E]   Found 0 "Got it" (line 848)
a note deleted for good before Keep the copy lands leaves the copy
  alone, with nothing said over it [E]   Found 0 "Got it" (line 867)
00:22 +36 -9: Some tests failed.
```

Green after the screen change: `00:12 +45: All tests passed!`
(42 + 3 new).

### Mutation

The lone `_Outcome` put back to `keepBothLabel` wired to `onKeepBoth`:
the same 9 tests fail (`00:09 +36 -9: Some tests failed.`), reverted.
A mutation that keeps *Got it* but wires it to `_keepBoth` is not
caught, and cannot be: over a lone copy `_keepBoth` sends the same
`AcknowledgeNotice` and says nothing (its F127 guard), so the two are
the same behaviour.

### Done gate at the tip, 2b5d1bd

```text
cd mobile && fvm dart format .     Formatted 215 files (0 changed)
cd mobile && fvm flutter analyze   No issues found! (ran in 2.6s)
cd mobile && fvm flutter test      01:03 +1527: All tests passed!
grep -rn "keepBothAloneExplanation" mobile/lib mobile/test   (nothing)
grep -n "the copy alone, and Keep both" mobile/doc/architecture/sync.md
                                                             (nothing)
git diff --stat 63f37ef -- core frontend mobile/lib/core mobile/packages
                                                             (empty)
```

### Frames

Rendered by a scratch widget test (not committed, deleted after) with
Roboto and MaterialIcons loaded from the pinned SDK's material_fonts,
at 1080x2400 physical and a device pixel ratio of 2.625, `AppTheme`
light and dark, text scale 1.0 and 2.0; each at the top and scrolled to
the end. 16 PNGs under `screenshots/B145-69df2bd/`, named
`<gone|trashed>-<light|dark>-<1x|font2x>-<top|end>.png`.

## Lead, before accept
- The lead amended the tip in agent1 (69df2bd -> 2b5d1bd): sync.md "Both notes kept" is said where two notes were on screen when it was pressed (the guard is evaluated at press time), and "Each is core commands" reworded. The frames stay under screenshots/B145-69df2bd/.

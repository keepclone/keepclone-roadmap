- 2026-10-18 lead: prepared under a lead; ready, no signal. The banner (row 1) is the lead's default, open to veto. Executor in its own worktree from 08e5928e. B201 touches the same function and lands after.

## Execution (branch fix/B200-keep-the-offered-typing-until-copied, tip c8644882)

Under a lead: it set `in-progress`, and took over `roady task review`
and the store commit; the executor commits the worked repository with
the lead's permission.

### The plan's assumptions, checked at 08e5928e

- `sayTypingCouldNotBePlaced` has one caller: held
  (`note_editor_screen.dart:416`, `_sayWhatCouldNotBePlaced`).
- No `showMaterialBanner`, `removeCurrentMaterialBanner`,
  `hideCurrentMaterialBanner` or `clearMaterialBanners` under
  `mobile/lib/`: held. The four `MaterialBanner`s there are widgets in
  `copy_notice_banner`, `systemic_hold_banner`, `update_required_banner`
  and `read_refused_banner`.
- `_typedIn` is called only from `_burstSentAgain`, and reads only
  `InsertText`, `TitleInsert` and `SplitLine`: held.
- `at` is counted in scalars: held (`input/scalar_offsets.dart`'s
  header; the emoji mutation below shows it in a test).
- `_clipboardOf`, `_trashElsewhere`, `_lockElsewhere`, `_pumpPushed`
  exist and `_Host` is a `Scaffold`: held.
- `B201` has not landed: held (backlog).

### Claims red at the base

The new tests run against the base code (scratch run, 300 tests, 8
failed):

- editor: the two checklist rows gave `'!!'`; the two body places gave
  `'!X'`.
- screen: the trash and the lock after the offer found no "Copy"; there
  was no "Dismiss"; the second offer replaced the first, so its second
  "Copy" was not found; the refusing clipboard left no sentence.
- Green at the base, as the plan expected: the emoji run, the return
  run, the offer over the screen beneath, Copy taking its offer away.

### Mutations (each restored after its run)

| # | Mutation | Red |
|---|---|---|
| 1 | Copy closes the banner at the tap, before the clipboard answers | the refusing clipboard: the sentence was gone |
| 2 | Dismiss calls `clearMaterialBanners` | the second offer after Dismiss: no "Copy" left |
| 3 | `close` without its once-guard | the late Copy after Dismiss: `'_materialBanners.first == controller': is not true` (scaffold.dart:521) |
| 4 | a place's end counted in UTF-16 units | the emoji run: `' 😀\n!'` |
| 5 | a return always opens a place of its own | the return run: `'!\n\nx'` |

### Dead ends, and what changed from the plan

- A first test for the once-guard pressed Copy twice before the
  clipboard answered. Mutation 3 left it green: both closes land while
  the first banner is still animating out, and Flutter accepts a
  second hide then. The guard matters only once its banner has gone:
  Copy waiting on a slow clipboard while Dismiss closes the banner,
  after which the next offer is the current one. The test now stages
  that (a clipboard that answers after a second). `_clipboardOf` took
  an `answersAfter` for it.
- The first return test typed the return first, so it could not tell
  a return that continues a place from one that opens a new one. It now
  types "!" before the return.
- The plan's claims list did not name the late Copy and the return
  run; both were added because the code carries a rule for each.
- `editor.md`'s trap now also binds `widgets/say_why_disabled.dart`, so
  `cairn context` hands the banner's reasoning to the next person who
  changes that file.

## Review round 1 (2026-10-18, tip c8644882, base 08e5928e)

Exit: **accept**. No findings, no signal.

Gate on c8644882, in the reviewer's own worktree:

```yaml
fvm dart format .:   267 files, 0 changed
fvm flutter analyze: no issues
fvm flutter test:    2406 passed
cairn arch check:    no findings
lines over 80:       none among the added lines
```

Mutations, each run on the offer group or the editor test file, then
reverted (`git diff` empty after):

| # | Mutation | Red |
|---|---|---|
| exec 1 | `_copy` calls `then` before the clipboard answers | the refusing clipboard |
| exec 3 | `close` without `closing` | the late Copy after Dismiss: scaffold.dart's `'_materialBanners.first == controller'` |
| exec 5 | a `'\n'` always opens a place | the return run |
| own A | `_typedIn` continues a place on any forward jump | two checklist rows: `'!!'` |
| own B | `removeCurrentMaterialBanner` before each offer | both second-offer tests and the late Copy test |
| own C | the editor clears the messenger's banners in `deactivate` | the offer over the screen beneath: sentence not found after `pageBack` (line 554), among framework noise from the probe |
| own D | the trash sentence removes the current banner | the trash said after it leaves the offer |
| own E | a delete-only burst gets the banner | a burst that only deleted is said without Copy: "Copy" found |

The two rewritten tests prove their claims: the late Copy test is red
only under the missing once-guard (exec 3), and the return test is red
under a return that opens a place (exec 5).

Boundaries, checked at the tip: `removeCurrentSnackBar` 16 sites
unchanged plus the delete-only one inside `sayTypingCouldNotBePlaced`;
no other messenger, `clearMaterialBanners` or `hideCurrent*` under
`mobile/lib/`; the sentence is the same text; `_burstSentAgain` and
`takeUnplacedTyping`'s body unchanged; the diff touches only
`mobile/lib/notes/editor/`, its tests and `editor.md`; the log line is
the base's, the exception only. ADR-0043's "offers it to copy" still
holds.
- 2026-10-18 lead: review round 1 at c8644882, exit accept, 0 findings, reviewer ran its own probes. Rebased without conflict onto 7d7281fb: tip cd8aa6e1; mobile suites and cairn arch check rerun by the lead.

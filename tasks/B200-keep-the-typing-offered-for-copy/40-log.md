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

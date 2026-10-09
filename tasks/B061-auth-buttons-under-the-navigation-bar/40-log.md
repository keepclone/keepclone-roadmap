# Log

- 2026-10-09 lead: prepared with no signal; veto row 1 taken (B181 and the sync screen folded in; B181 deprecated as replaced, 373184c). Readied; launched after T063 lands, since T063 edits the inside of the four body: lines B061 wraps. Finding to file (--milestone none): the notes list, trash and editor let content rest under the navigation bar, the new-note button and a side bar.

## Execution, at b2d52235 (branch fix/B061-auth-buttons-under-the-navigation-bar)

Assumptions, checked against b2d52235 (the plan read 3d04d23a):

```yaml
four Scaffolds have an AppBar, no bottomNavigationBar or footer:  held
no ancestor SafeArea:      held; grep -rn SafeArea mobile/lib names the start
                           and connect screens, the drawer, the viewer's
                           captions, the editor's bars and the sheets
CopyReviewScreen is a full route:  held; copy_notice_banner.dart pushes a
                           MaterialPageRoute
ListTile's side SafeArea:  held; list_tile.dart:1001 in 3.41.9 (.fvmrc),
                           SafeArea(top: false, bottom: false)
tests can set an inset and a text scale:  held; tester.view.padding and
                           platformDispatcher.textScaleFactorTestValue reach
                           MaterialApp's MediaQuery
```

What moved since 3d04d23a (T063 and T079 landed):

```yaml
passphrase_screen.dart:  build at 216-227, body: line 220; the failed read
                         is T063's TroublePanel; _form's
                         SingleChildScrollView at 233
devices_screen.dart:     build at 197-245, body: line 203; TroublePanel arm
copy_review_screen.dart: body: line 197; _Review's ListView 482,
                         _NoticeAlone's 551 (as planned)
sync_screen.dart:        body: line 91; CustomScrollView 93 (as planned)
```

The inset tests, run on the unchanged screens (b2d52235 plus the tests):

```yaml
passphrase, first passphrase, upright:  Expected <= 843.43  Actual 853.43
                                        Reason: Set passphrase
passphrase, changing one, upright:      Expected <= 843.43  Actual 853.43
                                        Reason: Remove passphrase
passphrase, the refusal sentence:       Expected <= 843.43  Actual 867.43
                                        Reason: Nothing was changed. …
passphrase, sideways:                   green: the form is 420 dp wide and
                                        centred, so it ends 190 dp short
                                        of a side bar on an 891 dp screen.
                                        Checked, clear; the test holds it
devices, sideways:                      Expected <= 843.43  Actual 875.43
                                        Reason: the API keys heading
devices, a row's margin sideways:       Expected [(16, 819.43) ×3]
                                        Actual   [(16, 843.43) ×3]
devices, upright to the end:            green: a ListView with no padding
                                        pads its end. Checked, clear
review, compared, largest font:         Expected <= 843.43  Actual 875.43
                                        Reason: The copy goes to the trash, …
review, compared, sideways:             Expected <= 843.43  Actual 875.43
                                        Reason: Both stay as separate notes, …
review, lone, largest font:             Expected <= 843.43  Actual 875.43
                                        Reason: The copy stays as a note …
review, lone, sideways:                 Expected <= 843.43  Actual 875.43
                                        Reason: This device was away …
review, copy-is-gone, largest font:     green: the body is one sentence and
                                        one button, shorter than the screen
                                        at 2.0, so its end is never near
                                        the bar. Checked, clear; held
review, copy-is-gone, sideways:         Expected <= 843.43  Actual 875.43
                                        Reason: This copy is not in your …
sync, upright to the end:               Expected <= 843.43  Actual 867.43
                                        Reason: RowCard
sync, sideways:                         Expected <= 843.43  Actual 851.43
                                        Reason: Retry
```

The Sync screen's gap, read and not seen in preparation, is real: both
claims went red.

Plan corrections:

- A row's margin: the plan's check (the leading icon's left edge is the
  same with and without a right-hand bar) could not fail with the bar on
  the right. `ListTile`'s side `SafeArea` takes `minimum:` its content
  padding, so the 48 dp inset replaces the 24 dp margin rather than
  adding to it: on the base the trailing action ends flush against the
  bar (843.43), with no margin. The test instead checks that the row
  moves left by exactly the bar's 48 dp, so its action ends 72 dp from
  the screen's edge (48 bar + 24 margin); a doubled inset would end it
  96 dp from the edge and fail the check. It was red on the
  base, so the Devices rows were not wholly "clear" as read: their
  action touched the bar.
- The checks cover every line (`RichText`), field and button the page
  has laid out, at its scroll end, not one named widget: one helper per
  test file, as the plan allows. A rect is taken through the render
  box's transform; the first version used `localToGlobal & size` and
  read a floating field label at its unscaled width (444 > 411).
- `dart format` re-indents what each `SafeArea` wraps, and in
  `sync_screen.dart` wraps two lines that the extra indent pushed past
  80 columns (`_Summary(…)`, `notesWithPicturesTooLarge:`). `git diff -w`
  shows only the `SafeArea` lines and those two.

Frames: `artifacts-3f0405c/` in this task's directory, drawn from
`3f0405c7` (after) and from the same tree with the four screens at
b2d52235 (before), with the scratch test beside them. One frame was
added to the plan's five: `passphrase-has-one-portrait-end`.

The passphrase frames do not show the defect. With Roboto at font scale
1.0 both forms are shorter than the S23's screen, so they never scroll
and end about 110 dp above the bar; before and after are the same
picture. The tests went red because a widget test draws text in its
own test font, which is wider, so the form there is taller than the
screen. The defect shows whenever the form is taller than the screen
(a larger font, a larger display size, a smaller phone), which is what
F111 saw on the device. The device check in the lead's batch is what
shows it at the phone's own settings.

- 2026-10-09 lead: executor tip 3f0405c7, one commit over b2d52235 (main); reviewed there. The executor reported, marked logged not escalated, that the passphrase frames show no defect at font scale 1.0 (the form fits the S23 screen); the phone check at the S23's own settings goes to the maintainer's batch. Lead's judgment: no decision open, no RFC.

- 2026-10-09 lead, review round 1: exit accept, 0 blocking findings, 2 nits, no RFC; the reviewer ran every probe but the phone check (no device). The lead sends the trap-wording nit back as a one-row doc fix for a re-check, since a trap is read as true.

## Review round 1

Exit accept with nits; the lead sent two back.

- The trap row "ListView, padding given" said the sides lie under the
  bars. A ListView given its own padding passes the inset on, so a
  ListTile inside it still clears a side bar. The row now says "ignores
  it, and passes all of it on", and that only a child honouring the side
  strips clears a side bar. Committed as 1f65aa71.
- The row-margin bullet above said the check "catches a doubled one
  (72 dp)". Reworded: after the change the action ends 72 dp from the
  edge (48 bar + 24 margin), and a doubled inset would end it at 96 dp.

Checks at 1f65aa71: dart format 0 changed, flutter analyze no issues,
flutter test +1984 all passed, cairn arch check no findings.

- 2026-10-09 lead, review round 2: exit accept, 0 findings, no RFC; the reviewer ran its probes itself; the phone check is left to the maintainer's batch (in the result). Tip 1f65aa71, two commits over b2d52235 (main); accepted.

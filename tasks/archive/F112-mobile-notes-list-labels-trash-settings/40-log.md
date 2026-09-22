# Log

## Baseline, at `9db7ea9` (before the first edit)

Branch `feat/F112-mobile-notes-list` cut from `9db7ea9` by sha.

```text
cd mobile && fvm flutter analyze                    No issues found! (7.0s)
cd mobile && fvm flutter test                       All tests passed! (298)
cd mobile && fvm dart format --output=none
            --set-exit-if-changed .                 78 files, 0 changed, exit 0
cairn arch check | grep "mobile/" | wc -l           0
^import 'package:keepclone_core  (lib)              1
^import 'package:keepclone_core  (test, tool)       0
revealSecret|secretFromText       (lib)             1
appflowy|flutter_bloc|drift|cryptography|http:      0
"write a note"  in main.dart                        1   (the thing deleted)
\.pinned\b  in mobile/lib/notes/list                1   (grep: no such dir)
package:keepclone/notes in lib/core, lib/auth       0
package:keepclone/notes/list in lib/notes/editor    0
```

Every line answered what `30-plan.md`'s gate says it answered at
`9db7ea9`. No pre-existing hit is being carried.

## The view's lifecycle: every claim, and the mutation that reddened it

Each line below is a production edit, the test run under it, and the
assertion it failed on. Restored after each.

**The generation gate — the id captured before an await is compared with
the one held.** The two halves cover each other (`dispose` clears the id,
so `_viewId == id` is already false once `_disposed` is), so both were
removed together: `_stillHolds(id) => true`.
Test `a window answer that lands after the screen went is dropped`:

```text
  Expected: an empty iterable
  Actual: [Instance of 'Card', Instance of 'Card', Instance of 'Card']
  Which: is not empty
  test/notes/list/open_notes_view_test.dart 181:23
```

**`NoSuchView` re-opens and mints a new id.** Mutation: the recovery
treats every refusal as a stop (`|| true` on the branch that gives up).
Test `a view the core no longer holds is re-opened, quietly`:

```text
  Expected: 'view-2'
  Actual: 'view-1'
  test/notes/list/open_notes_view_test.dart 227:27
```

**The recovery cannot loop.** Two mutations, because the bound has two
halves.

- The bound removed — the pass after a re-open may re-open again
  (`mayReopen: false` → `true`). Test
  `a re-open the core refuses is not asked again` **does not terminate**:
  `flutter test` was killed at 120s with no output. That is the failure
  the bound prevents, and it is a red the assertion never gets to state.
- The bound kept but made silent (`if (!mayReopen) return;` before the
  refusal is recorded), so the same test reaches its assertion:

```text
  Expected: <NotesViewTrouble.refused>
  Actual: <null>
  test/notes/list/open_notes_view_test.dart 253:25
```

**`dispose` closes the view.** Mutation: the close is not sent.
Test `the screen going closes the view exactly once`:

```text
  Expected: ['view-1']
  Actual: []
  Which: has too few elements
  test/notes/list/open_notes_view_test.dart 158:27
```

**The splice rebuilds from `ViewCount`, never from what is held.**
Mutation: `length: math.max(counted.count, _cards.length)` — a splice in
place. Test `a view that shrank drops the cards it left behind`:

```text
  Expected: <3>
  Actual: <5>
  test/notes/list/open_notes_view_test.dart 323:30
```

**A push without a pause.** Mutation: `void pause() {}`.
Test `a paused view asks the core for nothing`:

```text
  Expected: <3>
  Actual: <9>
  test/notes/list/open_notes_view_test.dart 373:41
```

**A pause without a resume.** Mutation: `resume` clears the flag and does
not drain. Test `and drains once when the route on top of it is left`:

```text
  Expected: <6>
  Actual: <2>
  test/notes/list/open_notes_view_test.dart 397:30
```

**Changed ranges arriving while paused union into one.** Mutation:
`union` answers the newer range alone. Same test:

```text
  Expected: 'note-0 v2'
  Actual: 'note-0 v1'
  test/notes/list/open_notes_view_test.dart 406:35
```

That last mutation survived the first version of the test, whose three
ranges ended with one covering the whole view — the union was doing
nothing the last range did not. The test now raises two ranges at
opposite ends and asserts both positions carry the rewrite.

## The masonry's claims, and their mutations

**The prediction equals the laid-out card.** The first mutation tried —
changing `NoteCardGeometry.titleGap` from 4 to 5 — reddened **nothing**,
and that is the point of the shared constant: both descriptions read it,
so it cannot drift. The mutation that models a real drift is a literal on
the widget side the metric never sees: `SizedBox(height: 5)` in place of
`SizedBox(height: NoteCardGeometry.titleGap)`. The matrix reddens on
every case, one pixel at a time:

```text
  Expected: <121.0>   Actual: <120.0>
  Expected: <229.0>   Actual: <228.0>
  Expected: <373.0>   Actual: <372.0>
```

**The extent is the packed height.** Mutation:
`computeMaxScrollOffset => _layout.extent * 1.5`. Test
`the packed height is what the sliver reports`:

```text
  Expected: a non-empty iterable
  Actual: ()
  Which: is empty
  test/notes/list/notes_list_screen_test.dart:173
```

Scrolling to what the scrollbar calls the end lands on blank space, so
there is no last card to measure. The test had to gain that
`isNotEmpty()` first: without it the mutation threw `Bad state: No
element` out of `find.byType(NoteCard).last` instead of failing an
assertion.

**A view that shrank leaves the person at the new end.** Two mutations
were tried and the first did not redden: building the `ScrollController`
in `build()` rather than keeping it on the `State` leaves the offset
where it was, because `Scrollable._updatePosition` hands the old position
to the new controller. The one that reddens is a rebuild from scratch —
`key: ValueKey(view.cards.length)` on the `CustomScrollView`:

```text
  Expected: <1956.0>
  Actual: <0.0>
  test/notes/list/notes_list_screen_test.dart:218
```

The test also had to be corrected first: it read `position` captured
before the shrink, which is the same object afterwards, so
`isLessThan(position.maxScrollExtent)` was comparing a value with itself.
It now captures the old extent as a number and re-reads the live position
off the scroll view after the shrink.

## Where the plan was departed from, and why

- **`masonry_layout.dart` is ported without `insertionIndexAt`** and the
  nearest-centre search under it. They are the drag's, and dragging a
  card is `F119`'s; code nothing calls is noise the next reader pays for.
  `F119` brings both back with the test that justifies them.
- **`layout/attachment_box_plan.dart` is a file the plan's list does not
  name.** The plan requires the collage's box to be reserved from the
  `Card`'s attachments so a card is the same height before a download as
  after; that is `frontend`'s `attachment_grid_plan.dart` ported over
  `CardAttachment`, and it is a second subject from the metric that adds
  its height in.
- **`NotesListScreen` takes an `onAccount` callback** rather than pushing
  `AccountScreen` itself. The plan's edge list gives the `list` slice
  `core` and `editor` and no more, and the drawer naming an auth screen
  would have added a third edge for one destination. The composition root
  already reaches `auth`, so it supplies the push and the screen keeps
  the pause around it.
- **The `list -> editor` edge has two `via` entries**, not one. The lead
  asked for the drawer's dead tiles to use `F113`'s "not built yet"
  affordance, which is `mobile/lib/notes/editor/widgets/say_why_disabled.dart`.
  Nothing under `editor/` is edited; the second port is declared rather
  than the sentence being written twice.
- **`open()`'s first draw may recover from `NoSuchView` once.** The plan
  has the initial draw at `mayReopen: false`. At that setting a core that
  answered `NoSuchView` to the very first `ViewCount` left the screen
  empty and silent — no cards, no sentence, no recovery. The bound that
  matters is one re-open per refresh, so the first draw recovers like any
  other and the pass that follows it records the refusal.

## Findings that were not fixed

- `NotePalette.controlSurfaceOf` is ported whole (V4) and nothing calls
  it: it is the fill a control on a coloured note wears, which `F118`'s
  colour sheet needs. Its contrast ceiling is documented on the member
  and has no test in this tree — the frontend's was in a file this unit
  does not port.
- The `.pinned` gate line has no row in `doc/toolbox.md`. It is a
  standing invariant of this slice rather than a check of this change,
  but `doc/toolbox.md` is not in this task's Files to Modify and adding
  a row is a decision about what the project ships. Named in
  `50-result.md` as follow-up.
- `AttachmentBoxPlan` has no test file of its own. Its behaviour is
  covered through the matrix — nine of the matrix's cases are pictures,
  including the unusable-dimensions one — and every number it produces is
  asserted against a laid-out card. A unit test over the packing order
  would be `F116`'s to add beside the tiles it draws.

## Close

Five working commits were squashed onto `9db7ea9`. The pre-squash tip
was `caad9a2`; the branch `feat/F112-mobile-notes-list` is now one
commit, `36cca6d`. Nothing was pushed. No command was refused.

The gate on the squashed commit: `fvm flutter analyze` clean,
`fvm flutter test` 590 passing, `fvm dart format --set-exit-if-changed`
clean, `cairn arch check | grep mobile/` 0, and the eight grep lines at
the values the plan states.

## Rebased onto B041

`git rebase --onto a7cd678 9db7ea9` — still one commit, same message and
footer. The tip is `97a1256` and its parent is `a7cd678`; the
pre-rebase tip was `36cca6d`.

**One conflict, in `mobile/doc/architecture.md`.** Both tasks edit the
index table at the same line: B041 extends the editor row's description
with "and the view an offset is counted in", and this task adds a
`notes-list.md` row after it. Resolved by keeping both — B041's wording
of the editor row, then the new row. The table now carries every page
once.

**The seams B041 moved touch nothing here, and the analyzer is what
says so.** It was run first and answered `No issues found!` with no
edit. The reason: no file of this task ever constructs a `Note`. Where
the list pushes the editor — `phase_route_test.dart`,
`no_secret_is_rendered_test.dart`'s walk, and the list's own "the plus
makes a note" test — the fakes answer `Reply.noteCreated` and then
`Reply.done`, because what those tests assert is that the route was
pushed and that nothing the core answered was rendered, not what the
editor drew. So the required `view` on `Note`, on `Command.edit` and on
`Command.holdCaret` reaches no call site of this task's, and nothing
here names `view` at all: the only `view:` in this slice is
`_NotesScrollView(view:)`, which is this screen's own notifier.

**`Failure.viewOutOfDate` falls into a default arm that writes its own
sentence.** The list has two switches over a `Failure` and both are
non-exhaustive by design — `_sayWhyNot` ends in `_ => 'That note could
not be made. Try again.'` and `_sentenceFor` in `_ => 'Your notes could
not be read. Try again.'`. `OpenNotesView` has no `Failure` switch at
all; it tests `is! Failure_NoSuchView`. A variant added to the wire
therefore lands on a fixed sentence rather than on an analyzer error,
and the value itself is never interpolated. The cost is the one this
shell already accepts: a new variant gets a general sentence until
somebody gives it a better one.

The re-gate on `97a1256`: `fvm flutter analyze` clean, `fvm flutter
test` **594** passing (this task's 590 plus B041's 4), format check
clean, `cairn arch check | grep mobile/` 0, the eight grep lines at
their stated values, and the boundary diff against `a7cd678` empty.

## After review, at `97a1256`

The review found four things. Three are defects and one is a hole in
the gate; all four are fixed on the same branch, which is squashed again
and rebased onto `5acb828` ("say why the core did not start", which
carries no task id).

### The kit offer minted before it asked (F1)

`offer_recovery_kit.dart` awaited `core.recoveryKit()` and only then
showed the dialog. `Command::RecoveryKit` mints a fresh server-side API
key (`core/crates/keepclone-core/src/account/keys.rs` → `mint_api_key`),
so every cold start of a phone whose kit was unsaved left a live key on
the account whether or not the person wanted one — and offline the mint
threw, the `on Object` swallowed it, and the one shot was already spent
before the settings read, so nothing was ever said.

**The plan's D3-A is where this came from.** Its wording is "if
`Settings.account.recoveryKitSaved` is false, send `RecoveryKit` and
show the dialog; dismissible", and the decision was taken as written.
What the option was weighing was *how often to ask*, not *what to send
before asking*; that the command mints is recorded two pages away, in
`mobile/doc/architecture/auth.md`. The plan is left as it was written —
it is the record of the decision that was taken — and the correction
lives in the code and in `mobile/doc/architecture/notes-list.md`.

The offer is now a question first: `Save your recovery kit?` with
`Save it` and `Not now`, and only `Save it` sends `RecoveryKit` and
opens the existing kit dialog. The kit dialog is unchanged — it is
reached only once the key exists, so its two actions still mark the kit
saved. The account screen's own `Recovery kit` row is untouched.

**Where the failures go, which the review asked to be written down:**

- *A settings read that did not answer leaves the shot unspent.* Nobody
  was asked anything, so no offer was made, and the next draw of the
  open phase reads the settings again. Saying something here would be a
  failure about a thing the person never asked for; losing the shot
  would mean the kit is never mentioned again in this process, and the
  offer is the only host there is.
- *A mint the core refuses is said*, in the offer's own sentence — "The
  kit could not be made just now. You can ask for it again at any time,
  under Account." By then the person tapped `Save it` and is waiting for
  something. Nothing of what the core answered is rendered.

`_offeredThisProcess` is set where the person is actually asked, after
the settings read and immediately before the question is shown. A second
flag, `_offerInFlight`, keeps a second draw of the open phase from
starting a second offer behind the first — without it the shot is not
enough, because two builds can both pass the check while the first
settings read is in flight. `Not now` is remembered in
`_offeredThisProcess` and nowhere else, which is D3-A's rejection of
remembering a decline across launches, kept.

`main.dart` is not touched: the call site already posts the offer from
`_open()` after the frame, which is all it needs to do.

### The offer had no test (F2)

Every test that reached `Phase.open` either set `recoveryKitSaved: true`
or refused `Command_Settings`, so the offer never fired and deleting it
kept the suite green. Eight tests now cover it —
`test/auth/offer_recovery_kit_test.dart` (seven, over a host widget that
stands in for the composition root, so a second "draw of the open phase"
is a second call in the same process) and one in `test/phase_route_test.dart`,
which is what makes deleting `_offerTheKit()` from `main.dart` red.

Each mutation below was applied to the production file, the test run,
the output recorded, and the file restored.

**The saved-kit guard removed.** Test `an account that has saved its kit
is not asked at all`:

```text
  Expected: no matching candidates
  Actual: _TextWidgetFinder:<Found 1 widget with text
          "Save your recovery kit?": [
  Which: means one was found but none were expected
```

**`RecoveryKit` sent before the ask** — the defect itself, as
`await core.recoveryKit();` on the line above the question. Five tests
red, which is the shape of the finding:

```text
  and nothing is minted before the person has said yes
    Expected: an empty iterable
    Actual: (Command.recoveryKit())
  saying yes mints the kit once and shows it
    Expected: <1>
    Actual: <2>
  saying not now mints nothing, and is not asked again
    Expected: an empty iterable
    Actual: (Command.recoveryKit())
  a kit the core would not mint says so                 [E]
  the open phase offers a kit the account has not saved [E]
```

**The one shot never spent** (`_offeredThisProcess = true` removed).
Test `saying not now mints nothing, and is not asked again`:

```text
  Expected: no matching candidates
  Actual: <Found 1 widget with text "Save your recovery kit?">
```

**The shot spent before the settings read** — the old ordering. Test
`a settings read that was refused spends no offer`:

```text
  Expected: exactly one matching candidate
  Actual: <Found 0 widgets with text "Save your recovery kit?": []>
```

**A refused mint goes quiet** (the dialog dropped from the `on Object`).
Test `a kit the core would not mint says so`:

```text
  Expected: exactly one matching candidate
  Actual: <Found 0 widgets with text containing could not be made: []>
```

**The offer returns before it asks** (`return;` after the settings
read). Six of the seven, plus the phase-route test, red.

**The composition root makes no offer** (`_offerTheKit();` deleted from
`main.dart`). Test `the open phase offers a kit the account has not
saved`:

```text
  Expected: exactly one matching candidate
  Actual: <Found 0 widgets with text "Save your recovery kit?": []>
```

### `Try again` after a failed start was dead (F3)

`_couldNotStart` was set and never cleared, so a retry that succeeded
opened a view and held it behind a `_Trouble` that stayed on screen for
ever. `_start()` now clears the flag on the read that succeeds, which is
the same call the retry goes through.

**The clear removed.** Test `and the notes are drawn once a retry has
answered`:

```text
  Expected: exactly one matching candidate
  Actual: _TypeWidgetFinder:<Found 0 widgets with type "NoteCard": []>
```

**The catch not setting the flag**, which is the trouble path itself.
Tests `settings that would not answer leave no view asked for` and `and
the notes are drawn once a retry has answered`, both red.

### The list's refusal sentence was outside the no-secret gate (F4)

`no_secret_is_rendered_test.dart` refused everything, so `_start()`'s
settings read failed first and `_sentenceFor` — the one place on the
screen holding a core `Failure` — was never rendered. The file's fake
gained a `refusingViews` setting that lets the settings answer and
refuses `ViewCount` and `ViewWindow` with the poisoned message, so the
screen gets past its own start and draws the sentence written from the
failure.

**The refusal interpolated into the sentence**
(`_ => 'Your notes could not be read: ${_view.refusal}. Try again.'`).
The poison walk is what fails, which is the claim the file makes:

```text
  Expected: a String that:
  Actual: 'Your notes could not be read:
          Failure.internal(message: correct-horse-battery-staple). Try
  Reason: a Text renders it
```

The assertion order in that test is deliberate: `_nothingShows` runs
before the exact-sentence `expect`, so the mutation reddens on the
secret and not on the wording.

### The re-gate

`fvm flutter analyze` clean, `fvm flutter test` **605** passing (594 plus
the eleven added here), `fvm dart format --set-exit-if-changed` clean,
`cairn arch check | grep mobile/` 0 — the ten findings it reports are
`core/`'s standing "no import goes through any of its via" notices —
`cairn adr check` no findings, and the plan's eight grep lines at the
values it states.

### Close, after review

The branch was squashed again onto `a7cd678` and rebased with
`git rebase --onto 5acb828 a7cd678`. **No conflict.** The review's
forecast held: `mobile/lib/main.dart` is the only file both touch, and
they touch different methods — `5acb828` adds an
`on CoreUnavailable catch (refusal)` arm to `_settle`, which this task
never edits, and this task's edits are the imports, `_theAccount`,
`_offerTheKit`, `Phase.open => _open()` and the reduced `_Probe`, all
below it. The merged file carries both.

One line of this task's own was over eighty characters and the
formatter does not rewrap a comment: the file-level doc comment in
`no_secret_is_rendered_test.dart`. Rewrapped, and the commit amended.

The tip is `845e070` and its parent is `5acb828`. Nothing was pushed
and nothing outside `mobile/` was written. The store is edited and not
committed.

The gate on `845e070`: `fvm dart format --set-exit-if-changed` clean,
`fvm flutter analyze` `No issues found!`, `fvm flutter test`
**605 passed**, `cairn arch check | grep mobile/` 0 of its 10 standing
`core/` notices, `cairn adr check` no findings, every Dart line at or
under eighty characters, and the plan's eight grep lines at 1, 0, 1, 0,
0, 0, 0, 0.

## After re-review at `845e070`

### The in-flight guard had nothing holding it (F5)

`offerRecoveryKitOnce` refuses a second call while the first is still
reading the settings, and the whole 605-test suite stayed green with
that refusal deleted. It is load-bearing: `_open()` schedules the offer
on **every** build, so a rotation or any rebuild while the first
settings read is outstanding is the second call, and two calls are two
questions and — once both are answered — two `RecoveryKit` sends, which
is two live API keys on the account.

The test that holds it is `two draws while the settings read is in
flight ask once`. The settings reply is held open on a `Completer` by a
`_HeldSettings` delegate that wraps the account's `FakeCoreClient` and
passes every other command straight through, so the offer is made
twice, the gate is released, and the claim is one question on screen and
one `Command_RecoveryKit` after `Show the kit`.

**The guard removed** (`if (_offeredThisProcess) return;`):

```text
Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 2 widgets with text "Save your recovery kit?": [
            Text("Save your recovery kit?", ...),
            Text("Save your recovery kit?", ...),
          ]>
   Which: is too many
```

No other test in the file moved, which is the point of recording it.

### A dismissal spent the launch's only offer (F6)

`showDialog` is barrier-dismissible and the back gesture closes it, and
the shot was spent the moment the question was drawn. A stray tap
outside the dialog therefore cost the whole launch's offer with no
decision taken — for the one unrecoverable loss in this product, on the
same reasoning that makes a refused settings read unspent. Keep's own
backup prompts come back after a dismissal too. `null` is now unspent,
and `_offeredThisProcess` is set on an answer: `Not now` still ends it
for the process.

Test `a question dismissed without an answer is asked again`.
**The shot spent on the ask** (`_offeredThisProcess = true` back above
`showDialog`, with `showIt != true` in place of the `null` arm):

```text
Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 0 widgets with text "Save your recovery kit?": []>
   Which: means none were found but one was expected
```

### The affirmative said something it does not do (F7)

`Save it` saved nothing: it mints a key and opens the kit dialog, where
the person still copies the text and confirms. It is `Show the kit`, and
the question's sentence carries the consequence — "Showing it makes a
fresh key for this account" — so the disclosure sits before the mint
rather than in the dialog after it. `notes-list.md`'s section and the
two by-hand rows follow the label.

### The reset moved into `setUp` (F8)

`no_secret_is_rendered_test.dart` called `resetRecoveryKitOffer()` inline
in the three tests that draw the open phase; the other two files that
touch the one-shot have it in `setUp`. It is in `setUp` here too, which
is one place a test can fail to remember rather than three.

### The gate after these

`fvm dart format .` 0 changed, `fvm flutter analyze` `No issues found!`,
`fvm flutter test` **607 passed**, `cairn arch check | grep mobile/` 0,
`cairn adr check` no findings, and every changed Dart line at or under
eighty characters. The commit was amended: the tip is `344a02b` and its
parent is still `5acb828`. Nothing was pushed, nothing outside `mobile/`
was written, and the store is edited and not committed.

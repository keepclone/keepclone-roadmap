# B057 review

## Round 1

Reviewed at `11df7cdc` (base `e5cdb09b`), in a detached worktree of my
own; the tree was left clean. Scratch outputs are `B057-*` in the
reviewer's scratchpad.

```yaml
criteria:
  - criterion: back or the close control during a batch leaves the mode
      closed when the run ends; the refusal is still said
    shown: yes
    by: >
      notes_list_selection_test.dart "back pressed while a batch is
      out ..." and "the close control tapped ...". Red under the base
      `_run` (unconditional holdOnly), green at the tip. Both check the
      sentence.
  - criterion: a selection made or changed during a batch stands; an
      untouched one holds exactly the refused notes, in every view
    shown: yes
    by: >
      "a selection made while a batch is out ..." red under the base
      `_run`. "a run nobody touched ... though a note left the view"
      and selection_test "a prune and a hold are not the person's
      change" red when keepOnly is counted as the person's; the Archive
      guard stays green under that mutation, as the log says. "Every
      view" rests on one `_run` path and a prune that only removes ids;
      no partly refused test in the archive or a label view (B126's
      ground), read on paper and holds.
  - criterion: a destination chosen before the read opens under the
      device's sort; no view under another sort on the way
    shown: yes
    by: >
      Both "before this device's settings are read" destination tests
      red when `_show` opens before the read: "Expected
      [ViewSort.title(zToA: false)] Actual (ViewSort.manual())".
  - criterion: the sort control and the column toggle write and open
      nothing before the read
    shown: yes
    by: >
      Guards removed: sort test red ("Expected: no matching
      candidates", the sheet opened), toggle test red ("Actual:
      Command.setNoteLayout(layout: NoteLayout.list)").
  - criterion: notes-list.md states both rules
    shown: yes, with finding 1
    by: >
      Both paragraphs absent at the base (grep count 0), present at the
      tip (2).

gates:
  dart format --set-exit-if-changed: 0 changed of 224
  flutter analyze: No issues found
  flutter test: 1948 passed, 0 failed
  cairn arch check: no findings
  cairn adr check: no findings
  lines over 80 added: none

boundaries: held. Six files changed; act_on_selection.dart,
  note_colour_sheet.dart, open_notes_view.dart, main.dart, pubspec and
  core untouched; `_runForTheSheet`, `_colourSelection`, `_stepBack`,
  the PopScope and `_deletedNotesReturned` have no hunk.

findings:
  - what: >
      notes-list.md:657 says a destination chosen before the read is
      recorded "and nothing is sent". Choosing Trash sends `TrashWindow`
      (`_show` -> `_enterTheTrash` -> `TrashActions.readWindow`), and
      opening the drawer already sent `Labels`. What the code holds
      back is the view: no `OpenView`.
    shown_by: >
      notes_list_screen.dart 782-787 (`_enterTheTrash` inside the
      setState, before the `_settingsRead` return); trash_actions.dart
      54-57; onDrawerChanged 886-889.
    fix: say "no view is opened" (or "no `OpenView` is sent").
  - what: >
      The `_Keep` fake (notes_list_selection_test.dart:173 `_write`)
      pins a note in the trash; the core refuses `SetPinned` into a
      trashed note with `NoteInTrash` (application.rs
      `writes_into_the_note`). The new guard test trashes `c` (705) and
      then pins it, so over the real core the run refuses two notes,
      not one, and the sentence would say "2 notes".
    shown_by: >
      Probe: a `SetPinned` branch refusing `Failure.noteInTrash` for a
      trashed note. The file passes (54), and the guard still goes red
      when the prune is counted. So the test's verdict holds; its
      scenario does not match the core.
    fix: >
      Make `_write` refuse `NoteInTrash` for a trashed note on pin,
      archive and colour, as the core does; the guard needs no other
      change.

paper checks:
  changesByPerson: >
    moved only by select, toggle, clear that change the set (`_tapped`,
    `_pressed`, `_lifted`, `_stepBack`, onClose). Not by keepOnly
    (another device's trash, a label view's prune, a note leaving the
    view), not by holdOnly (another run's narrowing). B209's returned
    note only adds to a view, and the prune only removes. B069's
    sign-out disposes the screen and `_run` returns before reading the
    counter. No other caller in lib/.
  drawer before the read: >
    `_show` sets `_showing` (and the trash's actions) and stops; the
    successful `_start` opens `_showing.filter` under the read sort.
    The last choice wins; nothing is lost. One OpenView: no `await`
    between `_settingsRead = true` and `_view.open`, and `open` records
    a second pair while one is in flight.
  sort and layout before the read: >
    ignored, nothing on screen. Keep has no such window (its toolbar
    acts at once), so it shows nothing either; after a failed read the
    "settings could not be read" screen explains a dead control. The
    veto table already names greyed buttons as the alternative.
  fakes: >
    `_SettingsHeld` forwards every command and holds only the Settings
    reply: true to the core. `_Keep`: finding 2.
  gate greps: >
    The doc grep is 0 at the base and 2 at the tip. The tests are the
    real gates, and each was seen red.

noticed:
  - notes-list.md 719-720 leaves "does nothing. A settings read" as a
    short line before an older line over 80; a re-flow would fix both.

signals: none

exit: back
```

## Round 2

Re-checked at `8d61bb13` (one commit over `11df7cdc`), in the same
detached worktree; left clean.

```yaml
finding 1 (doc says "nothing is sent"):
  closed: >
    notes-list.md:657 now says "and no view is opened", which is what
    `_show` holds back; TrashWindow and Labels are not denied.
finding 2 (fake pins a trashed note):
  closed: >
    `_Keep` routes SetPinned, SetArchived and SetColour through
    `_writeLive`, which answers `NoteInTrash` for a trashed note, as
    the core's `writes_into_the_note` does. Trash and Restore stay on
    `_write` and answer Done on a note already in that state, as the
    core does (`trash` returns Done when it stands in the trash;
    `Restore` is a plain meta write). Every other command falls to
    `Done`; none of those is sent for a trashed note in this file
    (the two tests that trash a note, 432 and 715, send only pins).
    The guard now also expects "2 notes could not be pinned. Try
    again."
  mutation: >
    keepOnly counted as the person's change: selection_test "a prune
    and a hold are not the person's change" and the widget guard "a
    run nobody touched leaves the refused notes in view selected,
    though a note left the view meanwhile" both red; restored.
noticed (re-flow):
  closed: the layout paragraph is re-flowed; no changed line is over 80.

gates:
  dart format --set-exit-if-changed: 0 changed of 224
  flutter analyze: No issues found
  flutter test: 1948 passed, 0 failed
  cairn arch check: no findings
  cairn adr check: no findings

signals: none

exit: accept
```

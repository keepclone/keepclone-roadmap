# B061 — plan

## Open to veto

Defaults taken in preparation, under a lead, without the maintainer.

| # | Default | Why | The other way |
| --- | --- | --- | --- |
| 1 | **One task for the cause.** `B181`'s screen (the kept-copy review) and the Sync screen come in; `B181` is then replaced by this task (deprecating it is the lead's step, not this preparation's). Epic moves from E03 to E14 (UX) | The same cause and the same one-line fix in each screen, with one way of testing it; four screens is still a small task. Two tasks would write the same test helper twice and leave the Sync screen to a third | Stay on the two auth screens; `B181` stays its own task, and the Sync screen is filed |
| 2 | **Content stops at the edge of the bar**: each screen's body sits in a `SafeArea`. Under the bar is the page's background | The shell's pattern already (connect and start screens, `auth.md`'s trap); one line per screen; it tells the children the padding is used, so a `ListTile` does not add it a second time | Pad inside each scroll view so the page scrolls under a transparent bar and only its end clears it, as Keep draws its notes list. On these pages the difference is a strip 24–48 dp tall that shows the background instead of passing rows; it costs per-screen padding arithmetic and a `ListTile` doubling its side margin unless the padding is also removed |
| 3 | **The notes list, the trash and the editor stay out**; the lead files them as one task | Other slices, the busiest files on the board, not seen on a phone yet; and Keep's look there is content under the bar with the last card clear of the new-note button, which is row 2's other way, not this fix | Take them into this sweep with row 2's other way |
| 4 | **No shared widget.** `SafeArea` is written in each of the four screens | It is the framework's one widget for this; a helper would need a slice every screen may reach, which `T063` is creating now (`lib/shared/`) | A `ClearOfTheBars` widget in `T063`'s shared slice, after it lands |
| 5 | **The rule is a trap** on `mobile/doc/architecture.md`, bound to every `mobile/lib/**/*_screen.dart` | `cairn context` then hands it to whoever writes or changes a screen, which is where it is missed; `mobile/CLAUDE.md` is left to `T063`, which edits it now | Also a bullet under Layout in `mobile/CLAUDE.md` |
| 6 | **"Hit-testable whole" becomes "laid out wholly clear of the inset"** in the criteria | The bar is not in Flutter's widget tree: a hit test lands on a button under it as well as beside it, so it could not fail. The rectangle against the inset can | Keep the wording; the evidence would have to be a device check alone |
| 7 | **Frames in light only**, before and after | The defect and the fix are positions; dark adds nothing to read | Light and dark, as `F134` drew |

## Analysis

Since Android 15 the app is drawn edge to edge. Flutter reports the
bars' area as `MediaQuery.padding` (and `viewPadding`); a `Scaffold`
with an `AppBar` removes the top from its body and keeps the bottom and
the sides, unless it has a `bottomNavigationBar`. Who then honours it
(pinned SDK, `widgets/scroll_view.dart` `BoxScrollView.buildSlivers`,
`material/list_tile.dart`, `widgets/safe_area.dart`):

```yaml
ListView, padding null:  pads its scroll direction by it; passes the
                         side padding on to its children
ListView, padding given: ignores it, and passes all of it on
SingleChildScrollView, CustomScrollView: ignore it, pass it on
ListTile:                pads its content by the side padding it is given
SafeArea:                pads by it and removes it for its children
```

The screens at 3d04d23a (`mobile/lib/`):

```yaml
auth/passphrase_screen.dart:
  228-238  Scaffold(appBar, body: switch → _CouldNotRead | loading | _form)
  243-244  _form: SingleChildScrollView(padding: EdgeInsets.all(24))
           > Center > ConstrainedBox(420) > Column. The column ends in
           BusyButton, Remove passphrase, the _said sentence; the end of
           the scroll is 24 dp above the screen's bottom, under a 48 dp
           three-button bar → "half under"
auth/devices_screen.dart:
  200-240  Scaffold(appBar, body: switch → _CouldNotRead | loading |
           ListView(no padding)). Bottom clear. Sideways the side
           padding reaches the children: _DeviceTile and _ApiKeyTile are
           ListTiles (clear); _SectionHeader (Padding 16) and the
           Padding(16) > FilledButton.tonal stretch to the full width,
           under a side bar
sync/copy_review_screen.dart:
  24       _padding = EdgeInsets.all(16)
  193-197  Scaffold(appBar, body: _body())
  200-206  _unreadable: Padding > Center > Text (short, not scrolled)
  481-482  _Review: LayoutBuilder > ListView(padding: _padding): bottom
           and sides; LayoutBuilder's maxWidth picks side by side (600)
  550-551  _NoticeAlone: ListView(padding: _padding): bottom and sides
sync/sync_screen.dart:
  88-136   Scaffold(appBar, body: CustomScrollView); the last
           SliverPadding ends in 24 dp: bottom and sides (read, not seen)
```

Checked and clear, by the same table: `auth/account_screen.dart`,
`settings/settings_screen.dart`, `notes/labels/labels_screen.dart`
(ListView without padding, rows are ListTiles; the settings section
headers are short); `auth/connect_screen.dart` and `start_screen.dart`
(inside a `SafeArea`); `auth/opening_screen.dart` (a short centred
column with no AppBar; at the largest font sideways it overflows, which
is `B058`'s).

Out (row 3): `notes/list/notes_list_screen.dart` and
`notes/list/trash_view.dart` (CustomScrollView, no end padding, and a
FAB over the last card), `notes/editor/note_editor_screen.dart` (its
bottom strip has a `SafeArea`; its body's side padding is unused).

**Keep.** Google Keep on Android 15 and later is edge to edge: its note
list scrolls under a transparent gesture bar, and its last card and
its buttons come to rest above the bar. No control or line of Keep's
rests under the bar. That last property is the one this task gives the
four screens (row 2 says what differs).

## Implementation Strategy

Wrap each of the four screens' `Scaffold.body` in `SafeArea` — the
whole body, so the loading text, the could-not-read panel and every
arm of the switch are inside it. The AppBar has already taken the top,
so the `SafeArea` pads the bottom and, sideways, the side the bar is on.
Nothing inside the bodies changes: the scroll views keep their own
padding, `_padding` stays 16, the passphrase form keeps its
`SingleChildScrollView > Center > ConstrainedBox(420)`.

Rejected on the way:

```yaml
one SafeArea for the whole app (MaterialApp.builder):
  turns edge to edge off everywhere: the notes list could not scroll
  under the bar, the picture viewer would not reach the screen's
  bottom, and every bottom sheet would sit on a strip of the page
padding + MediaQuery.paddingOf in each scroll view:
  the explicit padding does not remove the inset from the children, so
  a ListTile adds the side inset again (double margin sideways);
  it also needs a different line per kind of scroll view
a shared widget:   row 4
```

## Files to Modify

```yaml
mobile/lib/auth/passphrase_screen.dart:   body in a SafeArea
mobile/lib/auth/devices_screen.dart:      body in a SafeArea
mobile/lib/sync/copy_review_screen.dart:  body in a SafeArea
mobile/lib/sync/sync_screen.dart:         body in a SafeArea
mobile/test/auth/passphrase_screen_test.dart:  the bottom and side claims
mobile/test/auth/devices_screen_test.dart:     the side claims (and the
                                               bottom one)
mobile/test/sync/copy_notice_test.dart:   the review's claims, three
                                          bodies, font scale 2.0
mobile/test/sync/sync_screen_test.dart:   the Sync screen's claims
mobile/doc/architecture.md:               the trap (row 5): a section
                                          stating the claim, a trap block
                                          binding mobile/lib/**/*_screen.dart,
                                          the table above in prose, and
                                          what to write instead
```

A test helper that sets the inset may sit in each test file; one in
`test/support/` is not needed for four files and two slices.

## Task Checklist

1. Check the assumptions below against the tree; a broken one is a
   line in `40-log.md`.
2. Write the inset tests, run them red on the unchanged screens, and
   quote the failure lines in `40-log.md`. The claims, on a phone of
   411 × 891 dp, the bottom inset 48 dp, the side inset 48 dp
   sideways:
   - Passphrase, portrait, scrolled to the end, both forms (with and
     without a passphrase) and with the refusal sentence showing: every
     button and the sentence lie wholly above the bottom inset.
   - Devices, sideways with the bar on the right: `Create a key for a
     new device`, the API keys heading and each row's trailing action
     lie wholly left of the inset; a row's leading icon sits as far from
     the left edge as it does with no inset (no doubled margin).
   - Kept-copy review at font scale 2.0, scrolled to the end, in the
     compared, the lone and the copy-is-gone bodies: the last line lies
     wholly above the bottom inset; sideways, no button or line reaches
     into the side inset.
   - Sync screen, with enough rows to scroll, scrolled to the end: the
     last row lies wholly above the bottom inset; sideways, nothing
     reaches into the side inset.
   A claim that will not go red on the unchanged tree means that screen
   was clear: say so in the log and name it as checked, not fixed.
3. Wrap the four bodies; the tests go green.
4. The screens' existing tests pass without an edit to what they
   assert.
5. Name the clear screens in `50-result.md` with what showed each
   clear (the reading above, or a test).
6. The trap in `mobile/doc/architecture.md`; run `cairn context
   mobile/lib/auth/account_screen.dart` and see it listed.
7. Draw the frames (below) and write their path in `40-log.md`.
8. The done gate.

### Frames for the maintainer

A throwaway widget test draws the four screens with the inset and a
dark band painted over it to stand for the bar, so a frame shows what
would be under the bar. Drawn twice from the same test: before (on the
base commit) and after (on the change).

```yaml
phone:   1080 × 2340 px at 2.625 (411 × 891 dp), a Galaxy S23;
         portrait: top 24 dp, bottom 48 dp (three-button bar);
         sideways: 2340 × 1080 px, top 24 dp, right 48 dp
frames:  passphrase-portrait-end   no passphrase, scrolled to the end
         devices-sideways          three devices, two keys
         review-largest-font-end   the lone copy, font scale 2.0,
                                   scrolled to the end (B145 step 10)
         review-sideways           the compared copy, side by side
         sync-portrait-end         enough rows to scroll, at the end
names:   B061-<before|after>-<frame>.png
out:     artifacts-<sha>/ in the task directory; sha: the short commit
         the after frames are drawn from
files:   the PNGs and the scratch test beside them, B061-frames_test.dart
fonts:   Roboto and MaterialIcons from the pinned Flutter's cache
         (`.fvmrc` names the version), loaded as F134's scratch test did
never:   a golden file, a font, or the scratch test under mobile/
```

A veto from a frame becomes a follow-up task, not a reopening.

## Boundaries

- **No app-wide wrapper.** `main.dart`, `KeepcloneApp`, `PhaseRoute`
  and the `MaterialApp` are not touched; nothing changes the system
  bars (`SystemChrome`, the Android theme, the manifest). Edge to edge
  stays on for the whole app.
- **Only the four `body:` lines change** in the four screens. Inside
  them: no padding value, no layout widget, no word. In
  `copy_review_screen.dart`, `_padding`, `_gap` and `_sideBySideFrom`
  stay, and the side-by-side switch still reads the width it is given.
  In `passphrase_screen.dart` the form keeps its shape and
  `_remove`'s dialog and `_CouldNotRead` are not touched (`T063`
  replaces both).
- **No other screen is edited**: account, settings, labels, connect,
  start, opening (row 3 and the checked list). The connect screen's
  `SafeArea` is `B063`'s trap; the start screen is `B184`'s.
- **No dialog or sheet.** The rename and kit dialogs are `B058`'s, the
  yes/no question `T063`'s; the sheets already sit in `SafeArea`s.
- **The notes list, the trash and the editor are not touched** (row 3).
- **No shared widget, no new slice, no slice edge** (row 4).
- `frontend/` is read, never edited.

## Definition of done

Product checks, from `mobile/`, then the root:

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

The frames under `artifacts-<sha>/` in the task directory.

By hand, in the lead's phone batch (three-button navigation): the
passphrase screen in portrait scrolled to its end; the Devices screen
sideways; `B145`'s step 10 (font scale 2.0, the lone copy, scrolled to
its end); the Sync screen scrolled to its end.

Assumptions about the tree at 3d04d23a:

- The four screens' `Scaffold`s have an `AppBar` and no
  `bottomNavigationBar` or `persistentFooterButtons`, so their body's
  padding is the bottom and the sides.
- No ancestor of these routes wraps them in a `SafeArea` or removes
  the padding: `grep -rn SafeArea mobile/lib` names only the start and
  connect screens, the drawer, the picture viewer's captions, the
  editor's bars and the sheets.
- `CopyReviewScreen` is pushed as a full route, not shown in a sheet.
- `ListTile` in the pinned SDK wraps its content in
  `SafeArea(top: false, bottom: false)`, so the Devices rows clear a
  side bar today and the outer `SafeArea` leaves them nothing to add.
- `copy_notice_test.dart` and `sync_screen_test.dart` pump these
  screens in a `MaterialApp` whose view the test can give an inset and
  a text scale.

## Shared with tasks in flight

```yaml
T079:  editor test fakes, in review — nothing shared
T063:  being prepared; the same four screens and one test:
         auth/passphrase_screen.dart  _remove → confirmStep,
                                      _CouldNotRead → TroublePanel
         auth/devices_screen.dart     _CouldNotRead → TroublePanel,
                                      confirmStep's import
         sync/copy_review_screen.dart, sync/sync_screen.dart
                                      coreIsGone's import
         test/sync/copy_notice_test.dart  coreIsGone's import
       B061 changes the body: line, T063 the arms inside it and the
       imports: neighbouring lines, no shared decision. It also edits
       mobile/CLAUDE.md, which this task leaves alone (row 5)
B058:  being prepared; auth/devices_screen.dart's rename dialog
       (_NameADevice) and, likely, test/auth/devices_screen_test.dart;
       the opening screen's fit at the largest font is in its goal.
       Neighbouring code, no shared decision
B059:  auth/recovery_kit_dialog.dart only — nothing shared
on the board, not in flight:
  B181:  replaced by this task (row 1)
  B062, B160, T042: the device tiles' time, the review's Undo, the
         Sync screen's timestamps — the same files, other lines
```

## Risks

- **A test inset that never reaches the screen's padding is green
  before the fix.** The red run in step 2 is what shows the inset
  arrives; a claim that is green from the start is suspect before it
  is taken as "was clear".
- **The keyboard on the passphrase screen.** With the keyboard up,
  Flutter reports no bottom padding, so the `SafeArea` gives up its
  48 dp as the keyboard opens. The column hangs from the top of the
  scroll view, so nothing above the keyboard should move; the existing
  focus tests and the device check would show a jump.
- **Sideways, the review is 48 dp narrower.** On a phone narrower than
  648 dp sideways the comparison falls from side by side to stacked.
  The S23 is 891 dp sideways; the frame shows it.
- **The Sync screen's defect is read, not seen.** If its claims will
  not go red, it is named as checked and left unchanged.
- **The four pages no longer scroll under a gesture bar** (row 2): a
  plain strip shows below the content while scrolling. The frames show
  it; a veto is row 2's other way.

# Result — B016

## Commit

```text
fix(editor): keep a read-only note quiet, and give its grey controls a voice

Tapping a trashed note's body raised a keyboard nothing could be
typed into: `editable: false` stops edits and not the IME, and the
editor's keyboard service attaches on any selection — which is what
keeps a read-only note copyable. Dropping the service is the only
lever, and it takes the hardware copy shortcuts with it, so it is
spent only where there is a keyboard to keep down.

The controls the trash greys out answered nothing at all. They now
raise the notice the body raises, with the same way out of the
state. The more button stays as it is; it is the way out.
```

## Summary

Two defects in the editor's read-only mode, both of them the same promise
half-kept: a note that refuses an edit should refuse it *visibly*, and
without dragging a keyboard on screen to refuse it into.

**The keyboard.** `KeyboardServiceWidgetState._onSelectionChanged` attaches
the text input service on any non-null selection and never asks
`editorState.editable`; the attach ends in `TextInputConnection.show()`. A
read-only note still resolves a tap into a selection — that is what makes it
copyable — so the keyboard came up. Nothing intercepts that: the keyboard
interceptor sees IME *deltas*, not the attach, and `closeKeyboard()` is
`TextInput.clearClient`, not `TextInput.hide`. The one lever is
`disableKeyboardService`, and it removes the `commandShortcutEvents` with the
service — copy and select-all from a hardware keyboard. So it is gated:
`readOnly && _hasASoftKeyboard`, asked of `defaultTargetPlatform`. Android
and iOS drop the service, where AppFlowy's mobile copy affordance
(`MobileToolbarV2`) is not built here anyway; desktop and web keep it, where
Ctrl/Cmd+C *is* the copy path and there is no keyboard to raise. Selection
and scrolling are separate services and are untouched.

**The controls.** `_TapNotice` wraps the body and nothing else, so pin and
archive in the app bar and add, colour and formatting in the strip were
outside it — and a disabled `IconButton` registers no recognisers, so the tap
died where it landed. Each is now wrapped in `SayWhyDisabled`, which passes
its child through untouched when there is nothing to say and otherwise
catches the tap with an opaque `GestureDetector`. The callback rides on
`TrashActions`, so trashed-ness and what to say about it cannot travel
separately. The controls stay visibly disabled: this gives them an answer,
not a function.

**Trash only.** A note frozen by sync keeps the keyboard fix and gets no
notice: the attention strip above it already says why, and unlike the trash
there is no `Restore` to offer, so a snackbar would repeat the strip and end
in a dead end ([ADR-0024](../../../adr/0024-unapplicable-records-are-quarantined.md)
§"What the user sees").

## Changes

- `frontend/lib/notes/presentation/note_editor/widgets/say_why_disabled.dart`
  (new) — the wrapper, and a doc comment carrying why it is a
  `GestureDetector` here while the body's notice is a `Listener`.
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` —
  `disableKeyboardService` and the `_hasASoftKeyboard` getter;
  `_PinAndArchive` takes a nullable `onDisabledTap`, non-null only when
  `trashedAt != null`; `TrashActions` built with `_sayItCannotBeEdited`; a
  paragraph in the class docstring.
- `frontend/lib/notes/presentation/note_editor/widgets/editor_bottom_bar.dart`
  — `TrashActions.onDisabledTap`, and the three leading controls wrapped.
- `frontend/test/support/test_harness.dart` — `testWithHarness` forwards a
  `variant`. The one change outside this task's own files; see Tests.
- `frontend/test/notes/note_editor_screen_test.dart` — ten cases added, one
  comment replaced.
- `frontend/doc/architecture/{editor-screen,trash,things-that-bit-us,
  testing}.md` — see Documentation.

Not touched, deliberately: the more button, the label chips, semantics labels
(`B012` owns those), the notice's wording, and `appflowy_editor` itself. No
new dependency.

## Tests

`fvm flutter analyze` clean. `fvm flutter test` — 921 tests, all passing
(was 911).

On the trashed note: one case per disabled control — pin, archive, add,
colour, formatting — each tapping it and asserting the notice; restoring from
a control's notice keeps the user on the screen and clears `trashedAt`; the
more button still opens its sheet and raises no notice. On a live note: the
colour button opens the palette and says nothing. On a frozen note: pin and
formatting raise no notice and write nothing.

The keyboard half is asserted on the flag, because the behaviour it guards is
not reachable from a test host — `SelectionServiceWidget` picks its service
through `dart:io`, so `fvm flutter test` always builds the desktop one.
`disableKeyboardService` is true on a trashed note and on a frozen note under
`TargetPlatformVariant.only(TargetPlatform.android)`, false on a live note
there, and false on a trashed note under `TargetPlatformVariant.desktop()` —
which is the assertion the "still copyable" criterion rests on.

**Two things about the harness came out of this and are written down.** A
test host reports `TargetPlatform.android` on any OS (`defaultTargetPlatform`
checks for `FLUTTER_TEST`), so a platform-gated branch is not covered by
running the suite twice on different machines. And
`debugDefaultTargetPlatformOverride` cannot be assigned from a test body: the
binding asserts foundation's debug variables are unset the moment the body
returns, which is before `addTearDown` runs. `TargetPlatformVariant` sets and
restores it around the whole run, which is why `testWithHarness` now forwards
one.

**On a device** (`emulator-5554`, Android 16, backend on `:8080`), walked
twice — once with the three `lib/` files parked in a stash — because no test
here can fail for the keyboard half:

| | before (fix parked) | after |
| --- | --- | --- |
| keyboard after a tap in the body | **up** | down |
| keyboard after a long press | **up** | down |
| pin, archive, add, colour, formatting | **silent** | notice |
| more | sheet opened, silent | sheet opened, silent |
| restore from a control's notice | — | stayed in the editor, note editable |

Selection was checked on the same build: a long press highlights the word
under it, with the keyboard down and the notice up. No context menu appears
on either build — AppFlowy's mobile selection service offers handles and a
magnifier and no menu — so nothing here was taken away. `40-log.md` has the
step-by-step.

## Documentation

- `editor-screen.md` — the bullet recording this as accepted behaviour is
  replaced by a section on why `editable: false` is not enough, what the one
  lever costs, and why it is spent per platform; the bar's read-only
  paragraph gains what a greyed control does in the trash, and why the more
  button and a frozen note are left out.
- `trash.md` — the tap-notice paragraph now covers the controls as well as
  the title and body, and says why the two halves are wired differently.
- `things-that-bit-us.md` — two entries: `editable: false` does not stop the
  IME and only `disableKeyboardService` does, with what it costs; and a test
  host reports Android whatever it runs on.
- `testing.md` — one line, that `testWithHarness` forwards a `variant`.

No ADR is affected: nothing changes what the server sees, what is stored, or
what a frozen record is shown as. ADR-0024's "What the user sees" was
re-read, and the attention strip it asks for is unchanged.

## Follow-up

- **Two tasks claimed the id `B016`** — settled on 2026-08-16: this one keeps
  it, and the other became `B017-wrap-the-title-and-move-on-to-the-body`.
  Nothing but its id and its milestone entry changed.
- **A note frozen *while* the keyboard is up keeps it up.** Nothing closes
  the connection on that transition, and dropping the keyboard service in the
  same rebuild does not close it either. Unchanged by this task, and not in
  scope; it needs the screen to hide the IME on the transition, which is a
  different mechanism from anything here.
- **`golden_path_check.editor_is_open` cannot see a read-only editor.** A
  read-only `TextField` publishes no `EditText` — it comes out of
  `uiautomator dump` as a plain `View` carrying its text — so that predicate
  returns false on a trashed note. Nothing in the file is wrong today,
  because it never opens one; worth knowing before anyone extends it to the
  trash.
- **Mobile web loses Ctrl+C on a read-only note**, since
  `defaultTargetPlatform` reports Android or iOS in a phone browser.
  Accepted: special-casing `kIsWeb` would bring the keyboard back on a
  soft-keyboard target.

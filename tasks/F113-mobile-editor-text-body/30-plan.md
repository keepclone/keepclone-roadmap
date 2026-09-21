# Plan

# Open to veto

Defaults this preparation took because something had to be picked and
nothing a person would feel turns on them. Strike any line and the
executor takes the other side.

| # | Default taken | The other side |
|---|---|---|
| V1 | **No new pub dependency.** No `flutter_bloc`, no `provider`, no editor package. The view state lives in one `ChangeNotifier` the screen is given. | Add `flutter_bloc` and make it a cubit — but `mobile/pubspec.yaml` is shared with four sibling units and whoever adds it first decides for all five. |
| V2 | **The code lands in `mobile/lib/notes/editor/`** and a new slice `editor` owns it. `F112` will add a `notes` slice for the list; the two subtrees do not overlap. | `mobile/lib/notes/presentation/note_editor/` under one `notes` slice shared with `F112` — one `meta.yml` two branches both write. |
| V3 | **The coordinator class is `OpenNoteEditor`** (a `ChangeNotifier` in `open_note_editor.dart`). Not `EditorSession`: that name belonged to the Dart class that held the rules, and it is being deleted. | Any other name; it appears in about eight files. |
| V4 | **`readOnly` is a parameter of the screen, not something it derives.** `Note` carries no `trashed` field, so the screen that opened the editor says so — `F112`'s trash screen passes `true`. | Derive it — which means a new field on `Note` in `messages.rs`, i.e. a core change, not this unit's. |
| V5 | **The selection popup is Flutter's own** `AdaptiveTextSelectionToolbar`. The frontend's 440-line replacement existed because AppFlowy's popup was wrong; a plain `TextField` already gets the right one. | Port `note_selection_toolbar.dart` + `selection_actions.dart` for Share and the clipboard probe. |
| V6 | **The delay-a-reply test double is a decorator in the test file**, wrapping `FakeCoreClient`. `test/support/` is not touched. | Grow `FakeCoreClient` with a "hold the replies" mode — a shared file four other branches also hold. |
| V7 | **Heading and body text styles are defined inside this unit**, off `Theme.of(context).textTheme`. No `note_text_styles.dart`, no `app_theme.dart`, no `note_palette.dart` — `F112` brings those and whichever lands second adopts them. | Create the shared style file here and make `F112` adopt it. |
| V8 | **One entry in `main.dart`'s existing probe map** (`'write a note'`) creates a note and pushes the editor. That is the whole change to a shared file, and it is what makes the by-hand phone checks possible. | Leave `main.dart` alone and reach the editor only from tests — then nothing can be checked on a handset. |
| V9 | **Strings are the frontend's, verbatim** (`Title`, `Note`, `Clear title`, `Notes in Trash cannot be edited.`, `Empty note discarded`, the bar's six names, the toolbar's seven). | Re-word anything. |
| V10 | **Keep's stated spacing is carried over**: 45dp app bar → title, 24dp title → first body line, body pitch 1.25, caret 1dp neutral. | Re-measure. |
| V11 | **No `linux/` runner, no Rust target directory, no `cargo ndk`** in the executor's work. Everything the gate runs is Dart against fakes. | — |

---

# Decisions for the maintainer

Three forks where a person using the app would feel the difference.

## D1 — Does the text field wait for the core between keystrokes?

**From the user's side.** Somebody is typing a shopping list on a phone.
Every character they type is a durable commit in the core: 11–17 ms on a
real file today, of which the bridge is 0.13 ms (`F100`, 2026-09-21;
`T024` is removing it in parallel and needs no bridge change). If the
field waits for the core before showing the character, typing at speed
stutters and, worse, the field can visibly rewind — which is what the
`U009` spike does today (its `showFromCore` writes the core's older text
back over two characters the person has since typed).

**Google Keep.** Keep's field never lags; I cannot verify how Keep's
storage is driven, only that no stutter is observable.

```text
SD  one keystroke, the two shapes

 A) awaiting                      B) optimistic
  key ─▶ field                     key ─▶ field ─▶ frame drawn
         │ await edit                     │
         │ await note                     └─▶ edit ─┐  (not awaited)
         ◀─┘                                   hold ─┘
         frame drawn                      reply ─▶ only read, never
         (11–17 ms later)                          written back unless
                                                   the core says it moved
```

| | Option | Pro | Con |
|---|---|---|---|
| **A** | **Await the core per keystroke** — `U009`'s shape: `await edit`, then `await note`, then write the field. | One source of truth; the field is always exactly the core; nothing to reconcile. | Two round trips a character; the `_pending` chain queues them; the field rewinds under fast typing because a stale answer is written back with no generation check. `F100` forbids it outright until `T024` lands. |
| **B** | **Optimistic field, ordered sends, reconcile only on a named signal.** The shell diffs against the text it last accepted from the platform and sends operations in order without awaiting. It writes the field back only when a reply says `automatic: true`, a reply is a refusal, or a `NoteChanged { Remote }` lands. | No keystroke waits; offsets stay correct because the core applies operations in the order they were sent; divergence has exactly three causes and each has a test. | Needs a generation guard so a late reconcile cannot clobber a newer keystroke; needs a rule for reconciling while a composition is open (D2). |
| **C** | **Optimistic with a debounce** — batch a burst into one `InsertText`. | Fewer commands. | The typing undo step is the core's rule (`document.md`, D13: a step ends 1000 ms after its first edit, or at any non-character operation). A shell-side batch re-decides that in Dart, and a burst spanning a marker trigger changes what the core does. It puts a rule in the shell, which `ADR-0038` r4 forbids. |

**Recommendation: B.** It is what `F100` already requires, and the three
divergence causes are enumerable rather than open-ended. The
generation guard is the fix for the one real defect `U009` left.

## D2 — What happens to a correction or a remote edit that arrives while the person is composing?

**From the user's side.** Somebody is typing Japanese, or has a Gboard
word underlined mid-composition. At that moment either another device's
edit lands, or the core answers that it made an automatic edit (`*` +
space became `• `). If the shell writes the new text into the field now,
Android restarts the input method and whatever was being composed is
gone.

**This is not a guess — it is the platform, in the pinned SDK.**

```yaml
~/fvm/versions/3.41.9/packages/flutter/lib/src/widgets/editable_text.dart
  4731-4750  _didChangeTextEditingValue: setting controller.value
             synchronously calls _updateRemoteEditingValueIfNeeded
  3852-3862  _updateRemoteEditingValueIfNeeded: any value differing from
             _lastKnownRemoteTextEditingValue is pushed with
             setEditingState
  276-282    TextEditingController.text SETTER clears selection to -1 and
             composing to TextRange.empty — so `.text =` is always a
             composing change

~/fvm/versions/3.41.9/engine/src/flutter/shell/platform/android/
  io/flutter/plugin/editing/TextInputPlugin.java
  506-528    setTextInputEditingState: restarts the IME if and only if a
             composing region was open AND composingChanged() says it
             moved. "Many IMEs don't expect editors to commit composing
             text, so a restart is needed to reset their internal states."
  488-501    composingChanged: true when the region's length changed, or
             any character inside it did
  io/flutter/embedding/engine/systemchannels/TextInputChannel.java
  840-842    hasComposing(): composingStart >= 0 && composingEnd >
             composingStart
```

So with `composing: [-1, -1]` — every value the `U009` emulator reported
— a framework write **can never** restart input. That is exactly why the
emulator could not reproduce the failure r12 fears, and why it is a
physical-phone check.

**Google Keep.** Keep's phone editor does take live remote edits; what
it does mid-composition I have not observed and cannot verify.

| | Option | Pro | Con |
|---|---|---|---|
| **A** | **Write it in at once.** | The field is never stale. | Restarts the IME; the syllables being composed are lost. The exact failure `ADR-0039` r12 is afraid of. |
| **B** | **Hold the reconcile until the composition closes** and until there is a gap between keystrokes. The pending reason is remembered; the reconcile runs at the first moment `value.composing` is collapsed and nothing is in flight. | Nothing composed is lost; no restart; the wait is bounded by one word or one syllable run. | The field shows text older than the core for that window. A person typing without pause never sees a remote edit land — in practice the gap between two keystrokes is tens of milliseconds. |
| **C** | **Write it in and re-insert what was being composed.** | — | There is no supported way to restore an IME's internal composition state; the engine comment above says so plainly. Rejected. |

**Recommendation: B**, with the caret held by an anchor across the wait
(D3). One consequence worth stating: *repainting the marks is not a
write.* Bold applied to a selection changes `Note.lines[].spans` and not
the text, so the shell updates the run list and calls `notifyListeners()`
— no value write, no platform push, no restart, and the selection stays
where it was (`U009` G6).

## D3 — Where the caret goes when somebody else's edit lands

**From the user's side.** The caret is after "milk". Another device
inserts "oat " at the start of the note. If the shell keeps the raw
offset, the caret slides four characters back into the middle of the
person's own word.

**Google Keep.** Keep keeps the caret on the character it was on; this is
observable and it is what `ADR-0039` r12 asked the anchor for.

```text
SD  the anchor, and when it has to be taken

  caret at 8    "Oat milk"
    │
    ├── HoldCaret(8) ─────▶ CaretHeld { anchor_id: 1 }   BEFORE the import
    │
    │   a pass pulls "oat " inserted at 0
    │   NoteChanged { Remote }
    │
    └── ResolveCaret(1) ──▶ CaretAt { at: 12 }
                            "oat Oat milk", caret still after "milk"
```

An anchor taken **after** the import names a position in the already-moved
text, which is the raw offset again. The shell does not control when a
pass runs (`F109`/`F115` own the timer), so the anchor has to exist
before the news arrives.

| | Option | Pro | Con |
|---|---|---|---|
| **A** | **Hold an anchor after every operation and every caret move**, fire-and-forget. The newest `anchor_id` is the live one. | Always exact, whenever a remote edit lands. One extra command per keystroke, not awaited, 0.13 ms of bridge each. | Leaves one unresolved anchor per keystroke in the core's session until `CloseNote` — there is no release command by design. Cheap (a `u32` and a Loro cursor each) but unbounded within a session. |
| **B** | **Hold only when the caret moves without an operation**, and add the scalars the shell's own later operations moved the caret by. | One anchor per typing burst. | Wrong as soon as a remote insertion lands *between* two of the shell's own operations: the arithmetic assumes the text only moved the ways this device moved it. |
| **D** | **No anchor: after a remote edit, keep the field's own offset.** What `U009`'s `_onEvent` actually does. | Nothing to hold. | The caret slides. This is an anomaly Keep does not show, so it is a defect, not a default. |

**Recommendation: A**, and say so on the editor's doc page. If a long
session's anchor count ever matters, dropping superseded anchors is the
core's to do — a one-line follow-up, not this unit's.

---

# Analysis

## What exists in `mobile/` today (at `be400e5`)

```yaml
lib/main.dart:        the composition root and a per-phase probe. Phase.open
                      draws one line and no actions
lib/core/:            the whole seam. core_editor.dart already has
                      openNote, closeNote, note, edit, undo, redo,
                      holdCaret, resolveCaret, attachmentBytes;
                      core_notes.dart has addLabel, removeLabel, labels,
                      createLabel; core_client.dart has Sent(commandId, reply)
test/support/:        FakeCoreClient (two members), CoreHarness, GoldenPath
doc/slices/:          two slices, app and core. mobile/lib/notes/ is owned
                      by no slice — `cairn context mobile/lib/notes/` says so
pubspec.yaml:         flutter_secure_storage, keepclone_core, path_provider;
                      dev: flutter_test, flutter_lints, checks
analyze/test/format:  all clean and green at be400e5 (checked)
```

**No new message is needed.** Every operation this unit sends already
crosses: `InsertText`, `DeleteText`, `Backspace`, `DeleteForward`,
`SplitLine`, `CaretMoved`, `ToggleMark`, `ClearMarks`, `SetHeading`,
`TitleInsert`, `TitleDelete` are all variants of `Operation` in
`core/crates/keepclone-core/src/application/messages.rs:323-409`, and
`Command.edit(noteId:, operation:)` carries them. `api.rs`, the
`third_party` stubs and the generated halves are untouched.

## What the core answers, and what the shell must do with it

```yaml
Note:            title, lines[{spans[{text,bold,italic,underline}],
                 heading, checked, indented}], labels, attachments,
                 shows_checkboxes, pinned, archived, colour, updated_at,
                 can_undo, can_redo
                 -> there is NO plaintext field (U009's spike added one
                    to its own DTO). The shell joins the spans and puts a
                    '\n' between lines. That is the body's text, and the
                    same walk produces the styled runs
Edited:          changed, automatic, caret: Option<u32>, can_undo, can_redo
                 -> `automatic` is the signal that the core changed the
                    text beyond the operation: "* " became "• ", or a
                    return continued a marker and renumbered the lines
                    below (document.md, "Markers, and the backspace that
                    takes an automatic edit back")
Origin:          Local { command_id } | Remote  -> Sent.commandId is
                 readable before the reply, which is how an echo is told
                 from another device's edit
Failure:         NoteNotOpen, NoSuchAnchor, OffsetOutOfRange{at,end,length},
                 NoSuchLine, NoSuchGap — each a state to recover from by
                 re-reading the note, never a defect report
```

Two facts that will bite and belong on the doc page as traps:

- **`TitleInsert` turns `\r\n`, `\n` and `\r` each into one space**
  (`document.md`, "Title, registers, sets"). A paste carrying a line
  break makes the core's title differ from the field's, and `automatic`
  does not flag it. Any title insert whose text holds a break reconciles.
- **`Start` closes every editor session.** A hot restart, or another
  screen's `CloseNote`, leaves this screen holding a note the core no
  longer has open; every command then answers `NoteNotOpen` and the
  shell must reopen rather than go dead.

## What `U009` proved, and the one defect it left

Holds: the field and the core agree after every keystroke (G1); no edit
reaches outside the range the keyboard touched — `teh`→`the` is reported
as `eh`→`he` (G3); a mark does not move the selection (G6); the anchor
carried the caret across a remote edit without crossing the bridge.

Left: **no generation guard.** Type `a`, the reply is awaited; type `b`;
the first answer arrives holding text that ends `…a` while the field
already reads `…ab`, is not an echo, and is written back — the field
rewinds a character. D1's option B plus the generation check is the fix.

Also left, and carried into this unit's design: the mapping is
surrogate-pair-exact and grapheme-blind (no `Characters`, no ZWJ logic).
That is correct for the diff — deleting a ZWJ family is several scalars,
so it becomes one `DeleteText` over the whole cluster, which is right —
but it is why "one backspace removes one grapheme" is a phone check and
not a unit test.

## What is ported out of `frontend/`, and what is not

`frontend/lib/notes/presentation/note_editor/**` is the reference for
Keep's phone behaviour and is **never edited or imported**. The screen
keeps its layout, its strings and its Keep rules; everything that decides
what typing *means* stays behind, because it is the core's now:
`marker_typing.dart`, `line_reorder_*`, the allow/deny shortcut lists in
`note_editor_style.dart`, and everything reached through `EditorSession`,
`NoteService`, `TextMarkup`, `ChecklistView`.

The body is not ported at all: `AppFlowyEditor` becomes one `TextField`.

---

# Implementation Strategy

## The screen

```text
SC  NoteEditorScreen — what is pinned and what scrolls

┌──────────────────────────────────────────────┐
│ AppBar   scrolledUnderElevation: 0           │ PINNED
│                       [ Pin ]  [ Archive ]   │ rounded pills
└──────────────────────────────────────────────┘
│ ONE scroll view, horizontal inset 16         │
│                                              │
│   45dp                                       │ SCROLLS
│   Title           hint "Title", wraps, no cap│
│                              [x] Clear title │ over the field,
│   24dp                                       │ only while focused
│   the body — one TextField, pitch 1.25,      │ and non-empty
│   placeholder "Note" while the whole body    │
│   is empty, runs painted from the core's     │
│   spans, two heading levels                  │
│                                              │
│   (work) (home)       label chips, no fill,  │
│                       nothing if unlabelled  │
├──────────────────────────────────────────────┤
│ bottomNavigationBar, padded by                │ PINNED, rides
│   MediaQuery.viewInsets.bottom                │ the keyboard
│   A) (+) (palette) (A) [(undo)(redo)] … (…)  │
│   B) < H1 H2 Aa | B I U  clear >        (x)  │ replaces A
└──────────────────────────────────────────────┘
```

Everything of the note is in one scroll view — Keep scrolls the title
away with the body, and the chips belong under the body. Only the app bar
and the bottom strip are outside it.

## The one input layer

Four pure files under `input/`, with no Flutter, no note id and no core
client in them, so they are unit-testable and **`F114` reuses them
unchanged**:

```yaml
scalar_offsets.dart:  scalarsBefore(text, units) / unitsBefore(text, scalars)
                      / scalarLength(text). A unit landing inside a
                      surrogate pair counts the whole pair — half a scalar
                      is not a position the core has
text_delta.dart:      diffTexts(before, after) -> TextDelta{start,
                      removedEnd, inserted}, all in UTF-16 units. Prefix
                      forward, suffix backward, both snapped off a
                      surrogate boundary. Deliberately not the smallest
                      edit: it is the description the input method's own
                      edit produced, which is what G3 is about
body_operations.dart: TextDelta -> List<Operation>, converting to scalars
                      exactly once. One removed scalar under a collapsed
                      caret at the delta's start is Backspace (only a
                      backspace takes back an automatic marker edit and
                      only a backspace joins at a line's start); anything
                      else removed is DeleteText; inserted text splits at
                      every '\n' into SplitLine; a replacement is a delete
                      then an insert, because the core has no replace and
                      autocorrect is a replacement
title_operations.dart: the same delta into TitleDelete + TitleInsert
note_text.dart:       Note.lines -> the body's text, and the styled runs
                      that paint over it
```

## Keeping the field and the core in agreement — `OpenNoteEditor`

View state only. It holds no rule: it never decides what a marker is,
what a heading does to the text, how typing groups into undo steps, or
what a checklist is.

```yaml
_shown:        the text the shell last accepted from the platform. It is
               the diff baseline, and it is what the core will hold once
               every sent operation has been applied
_generation:   incremented on every accepted platform value and on every
               write the shell makes
_inFlight:     operations sent and not yet answered
_reconcile:    why the field and the core may disagree — unset, or one of
               {automatic, refused, remote, notOpen}
_anchorId:     the newest caret anchor the core handed back
```

**A keystroke** (nothing is awaited, so the frame is already drawn):

```text
1  delta = diffTexts(_shown, next.text)
2  delta empty  ->  send CaretMoved, send HoldCaret, return
3  ops = operationsFor(delta, before: _shown, caretCollapsedAtStart: …)
4  _shown = next.text ; _generation++
5  send each op in order; send HoldCaret. No await anywhere
6  each reply, when it lands: automatic or a refusal sets _reconcile
```

**A reconcile** runs only when `_reconcile` is set, `_inFlight` is empty,
and `value.composing.isCollapsed` (D2). It re-reads the note, resolves
the anchor, and — if `_generation` has not moved while it was reading —
writes `controller.value` once, with `composing: TextRange.empty` and
the caret at `unitsBefore(text, at)`. If the generation moved, it
discards the answer and asks again; under continuous typing it waits for
the gap, which is what makes it converge.

**`NoteChanged`** with `Origin.local(commandId:)` matching a command this
screen sent is its own echo and is ignored; `Origin.remote()` sets
`_reconcile`.

**Marks and headings** send their operation and set no reconcile of the
text: the run list is refreshed from `Note.lines` and `notifyListeners()`
repaints it. No value write, so the selection stays and the IME is not
touched.

## Permanent failures, each a test rather than a risk

| Failure | The claim its test pins |
|---|---|
| The field and the core disagree and never reconverge | After the fake refuses one edit, the field ends up showing what `Command.note` answers |
| An edit refused while the field already shows it | The refused character is taken off the field by the reconcile, not left standing as text the core never took |
| A late answer rewinds the field | With the `note` reply withheld and two further keystrokes accepted, releasing the reply leaves every typed character on screen |
| A session that cannot be reopened | A command answering `NoteNotOpen` makes the screen send `OpenNote` again and carry on; it does not go dead |
| A composition destroyed by a remote edit | With `composing` valid on the controller, a `NoteChanged { Remote }` changes no value; once composing is collapsed the core's text is there |
| The caret slides under somebody else's insertion | With `ResolveCaret` answering a larger offset, the selection is at the units for it, and no raw offset was kept |
| A leaked session | Leaving the screen sends `CloseNote` |

---

# Files to Modify

```yaml
new, mobile/lib/notes/editor/:
  note_editor_screen.dart     the scaffold, the scroll view, the bars, back
  open_note_editor.dart       the ChangeNotifier above; the whole of D1-D3
  note_body_controller.dart   TextEditingController holding the core's runs;
                              buildTextSpan clips them to the text, because
                              between a keystroke and an answer the runs and
                              the text disagree for one turn
  note_body_field.dart        the one TextField over the body, its placeholder
  note_title_field.dart       the title field, its `next` key, its clear
  input/scalar_offsets.dart   }
  input/text_delta.dart       } pure; no Flutter, no note, no core client
  input/body_operations.dart  }
  input/title_operations.dart }
  input/note_text.dart        Note.lines -> text and styled runs
  widgets/markup_toolbar.dart      H1 H2 Aa | B I U clear, close pinned
  widgets/editor_bottom_bar.dart   the six controls and their placeholders
  widgets/note_label_chips.dart    the chips under the body
  widgets/hashtag_under_caret.dart derives the `#token` being typed
  widgets/inline_label_picker.dart the card: create row first, then matches
  widgets/say_why_disabled.dart    answers a tap on a greyed control
  widgets/raise_keyboard_on_tap.dart  a tap always brings the keyboard back

new, mobile/test/notes/editor/:
  input/*_test.dart           the mapping, the diff and the operations, as
                              unit tests (U009's sixteen are the floor)
  note_editor_screen_test.dart  the screen against the shared fake
  open_note_editor_test.dart    the seven permanent-failure claims

new, docs:
  mobile/doc/architecture/editor.md   the editor's page; the platform facts
                                      this unit learns go here as trap:
                                      blocks (doc/architecture/traps/schema.yml)
  mobile/doc/slices/editor/meta.yml   owns mobile/lib/notes/editor/**,
                                      mobile/test/notes/editor/**;
                                      may_depend_on core via mobile/lib/core/**
  mobile/doc/slices/editor/editor.md  the page beside it

edited, shared with F111/F112/F115/F116 — keep each change to one line:
  mobile/lib/main.dart               ONE entry in the Phase.open probe's
                                     `doing` map: create a note, push the
                                     editor. Nothing else in this file
  mobile/doc/slices/README.md        one row in the slice table
  mobile/doc/architecture.md         one row in the page index, and the
                                     editor's directory in "The shape today"

NOT edited: mobile/pubspec.yaml, mobile/lib/core/**, mobile/test/support/**,
            anything under frontend/, core/ or mobile/packages/
```

---

# Task Checklist

1. Read `mobile/CLAUDE.md`, the root `CLAUDE.md`, and run
   `cairn context mobile/lib/notes/` and `cairn context mobile/lib/main.dart`.
   Establish the baseline: `fvm flutter analyze` clean, `fvm flutter test`
   green, every gate grep at the number the gate states.
2. Build `input/` — the four pure files — and their unit tests first. They
   are the only part with a right answer independent of the screen, and
   `F114` inherits them.
3. Build `note_body_controller.dart`: the core's runs painted over the
   field's text, clipped to it, and `deltaFor(value)`. **Never `.text =`.**
4. Build `open_note_editor.dart`: open, read, the keystroke path, the
   reconcile, the anchor, `can_undo`/`can_redo`, `NoteNotOpen` recovery,
   close. Write the seven permanent-failure tests against it.
5. Build the screen: the scroll view, the title, the body, the app bar's
   pin and archive, the back that discards an empty new note.
6. Build the bottom strip and the markup toolbar it swaps with, above the
   keyboard.
7. Build the label chips and the `#` picker.
8. Read-only: keyboard down, controls greyed and answering, the trash
   notice with its `Restore`.
9. Widget tests for the screen against `FakeCoreClient`, with the delaying
   decorator in the test file.
10. Write `mobile/doc/architecture/editor.md` with the platform facts as
    `trap:` blocks, and register the slice.
11. The one line in `main.dart`, and the three one-row doc edits.
12. Run the whole Definition of done, then hand the six by-hand checks to
    the maintainer with the build lines below. The executor does not
    build the APK: this worktree compiles no Rust.

---

# Boundaries

```yaml
the wire:
  - core/bindings/flutter/src/api.rs, the third_party stubs, the generated
    halves and mobile/packages/keepclone_core/** are NOT touched. This unit
    needs no new message; if the executor believes it does, it stops and
    says so rather than editing them — that is a serial change in F110's
    files, taken one at a time
  - core/ is not edited at all, and the executor compiles no Rust: this
    worktree needs no core/target directory, no cargo ndk and no linux/
    runner, and `fvm flutter test` passes with no core library present.
    The APK for the phone checks is built by the maintainer, from a
    checkout that already has a core build — the executor's work ends at
    the Dart gate
the seam:
  - mobile/lib/core/** is F110's and is shared with four sibling units.
    Do not add a typed extension there; everything this unit needs is
    already on core_editor.dart and core_notes.dart
  - mobile/test/support/fake_core_client.dart and core_harness.dart are the
    one shared fake. Do not grow them. A double that withholds a reply is a
    decorator in the test file that needs it
frontend/:
  - read-only. Nothing under frontend/ is edited and nothing imports from it
dependencies:
  - no entry is added to mobile/pubspec.yaml. No editor package, no
    flutter_bloc, no provider, no router
what must not move into Dart:
  - no Dart code decides what a list marker is, when a marker continues,
    how numbered lines renumber, how typing groups into undo steps, what a
    checklist is, or which notes a view holds. Every one of those is the
    core's (document.md). The shell sends operations and draws answers
  - no operation is batched, debounced or coalesced before it is sent: the
    typing undo step is the core's rule and a shell-side batch re-decides it
the text field:
  - TextEditingController.text is never assigned anywhere in this unit.
    Its setter clears the composing range (editable_text.dart:276-282),
    which restarts the IME. Writes go through `controller.value`
  - no write to the controller while value.composing is valid, unless the
    value is identical. TextInputPlugin.java:506-528 is why
  - the keystroke path awaits nothing from the core
out of this unit, each a one-line follow-up:
  - checkboxes and everything per-line — F114
  - pictures, the attachment grid above the title — F116
  - the note's surface colour and the palette sheet — F112 brings
    note_palette.dart; whichever lands second wires it
  - the attention strip and the conflict-copy strip — F115's sync surface
    and copy notice (ADR-0030 is superseded by ADR-0040; the hold those
    strips announced does not exist under the CRDT)
  - search in note (F022), Copy/Send/Drawing/Recording — they keep the
    frontend's "This is not built yet." placeholder
  - Share on the selection popup, and the clipboard probe behind it
  - link marks: Mark is Bold, Italic and Underline and nothing else
```

---

# Definition of done

## The executor's gate — every line was run at `be400e5` and does what it says

```sh
cd mobile && fvm flutter analyze                             # No issues found!
cd mobile && fvm flutter test                                # all green
cd mobile && fvm dart format --output=none --set-exit-if-changed .
cairn arch check 2>&1 | grep "mobile/" | wc -l               # 0
grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l            # 1
grep -rn "^import 'package:keepclone_core" mobile/test mobile/tool | wc -l  # 0
grep -rln "revealSecret\|secretFromText" mobile/lib | wc -l             # 1
grep -n "appflowy\|flutter_bloc\|drift" mobile/pubspec.yaml | wc -l     # 0
grep -rn "\.text = " mobile/lib/notes | wc -l                           # 0
grep -rn "package:keepclone/notes" mobile/lib/core mobile/test/core | wc -l  # 0
```

`fvm flutter test` is the line that matters most: it collects
`mobile/test` only and passes **with no core library built**, which is
what a fresh checkout runs. The two greps at the end are about this
change and nothing else — the first says the controller's text setter is
nowhere in the editor, the second that the seam did not learn about a
feature slice.

Claims the suite has to carry, beyond the seven permanent failures:

- no keystroke waits: with every reply withheld, N keystrokes leave N
  characters on the field and N `Command.edit`s sent in order;
- `teh` → `the` reaches the core as `eh` → `he` and nothing wider;
- an emoji is one scalar and two units, in both directions, and no diff
  boundary ever splits a surrogate pair;
- a return is a `SplitLine`, never an inserted `\n`;
- one removed scalar under a collapsed caret is a `Backspace`, a removed
  selection is a `DeleteText`;
- bold over a selected word leaves the selection where it was;
- the title's keyboard key hands the caret to the **end** of the body;
- backing out of a note this screen created that holds nothing trashes it
  and says `Empty note discarded`;
- a trashed note keeps its keyboard down, greys its controls, and answers
  a tap with `Notes in Trash cannot be edited.` and a `Restore`.

## By hand, by the maintainer, on a physical Android phone

`adb devices` on this machine lists **only `emulator-5554`** (checked,
2026-09-21). None of the six can run here, and none of them is written as
a gate line. The emulator and its AVD are not touched by this unit.

**The maintainer builds the APK**, from a checkout that already has a
core build — the executor's worktree compiles no Rust (Boundaries). The
spellings are `doc/toolbox.md`'s rows:

```sh
cd core && ANDROID_NDK_HOME=$ANDROID_HOME/ndk/28.2.13676358 \
  cargo ndk -t arm64-v8a -t x86_64 \
    -o ../mobile/android/app/src/main/jniLibs \
    build --release -p keepclone-flutter
cd mobile && fvm flutter build apk --release \
  --target-platform android-arm64,android-x64
adb install -r mobile/build/app/outputs/flutter-apk/app-release.apk
adb logcat -d -s keepclone:*
```

The release manifest carries no `INTERNET` permission (`U009`), so the
two checks that need a second device are run from the **debug** APK
against the stack on `:8080`; the other four need no server. The second
device is `core/target/release/examples/second_device`
(`doc/toolbox.md`). A phone on USB reaches the stack on this machine
through `adb reverse tcp:8080 tcp:8080`, after which the app's server
address is `http://127.0.0.1:8080`.

Enter the editor from the probe's `write a note` action. **Write the
handset and the keyboard down beside every verdict**, in the task's
`50-result.md`:

| # | Check | How |
|---|---|---|
| 1 | A composing region opens at all, and typing through it leaves the field and the core in agreement | Type a word slowly; the composing underline is the signal. Reopen the note and read it back |
| 2 | Autocorrect replacing a word produces a delete and an insert over the range the keyboard touched, and nothing wider | Type `teh ` and let the keyboard correct it. Read it back |
| 3 | An emoji or ZWJ sequence entered from the keyboard's own picker round-trips, and one backspace removes one grapheme | Insert a family emoji from the picker; one backspace; read it back |
| 4 | A remote edit landing mid-composition does not restart input or lose what is being composed | Debug APK against `:8080`. Begin composing a word; run `second_device` inserting text at offset 0; the composition survives and the remote text arrives when it commits |
| 5 | The same under a second keyboard | Repeat 1–3 with Samsung's keyboard |
| 6 | The same for CJK | Repeat 1–3 with a Japanese or Chinese IME, where a composing region is unavoidable |

Whatever these find goes on `mobile/doc/architecture/editor.md` as a
`trap:` block, because it is a fact about the platform that the next
person would otherwise get wrong. If 1 or 4 fails, the fix is inside
`open_note_editor.dart`'s reconcile rule and nowhere else — that is what
D2 is for.

The keystroke round-trip number is **not** re-measured here: it already
has a home in `mobile/tool/measure/core_bridge_test.dart`, which times
two hundred keystrokes over the real bridge on a release library, and
`T024` is what moves it. With D1's option B the round trip is off the
typing path anyway, so the number this unit is judged on is that no
keystroke waits for it, which the suite pins.

---

# Risks

```yaml
the composing region is still unmet:
  every design choice about it is read off the pinned SDK and the Android
  embedding rather than observed. The reading is precise and cited, and
  check 1 is what turns it into an observation. If it is wrong, the shape
  that changes is the reconcile's wait condition, not the input layer
the reconcile waits for a gap between keystrokes:
  somebody typing without pause does not see a remote edit land until they
  stop. The gap is tens of milliseconds in practice. What would show a
  problem is a phone check where text arrives visibly late; the remedy is
  a maximum wait, and it is not built until something needs it
five branches meet at rebase:
  pubspec.yaml is untouched here, main.dart takes one map entry, and the
  three doc edits are one row each. What could still conflict is the slice
  table's ordering, which is a two-line resolution
the screen is large:
  the frontend's is 1900 lines with a 4523-line test beside it. This one is
  smaller because the body is a TextField and the rules are gone, but the
  checklist below step 5 is where the work actually is. Nothing in it is
  unknown; it is volume
grapheme clusters are not modelled:
  the mapping is scalar-exact and cluster-blind, which is correct for the
  diff and for every offset the core takes. Check 3 is what says whether
  the platform's own grapheme-aware backspace makes that enough
```

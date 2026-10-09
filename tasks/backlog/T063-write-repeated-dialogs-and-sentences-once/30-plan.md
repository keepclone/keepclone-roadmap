# T063 plan: one question, one panel, one sentence, one holding fake

The work falls into two halves that share no file: **Part A** in
`mobile/lib` (the question, the panel, the sentences) and **Part B** in
`mobile/test` (the holding fake). Preparation recommends splitting
Part B into a task of its own (V10); every section below keeps the two
apart so `task-split` can lift Part B out unchanged.

## Open to veto

Decisions:

| # | Default taken | Why | The other way |
|---|---|---|---|
| V1 | The shared pieces live in a **new slice `shared`**: `mobile/lib/shared/**`, `mobile/test/shared/**`, reaching nothing. `auth`, `editor`, `labels`, `list`, `pictures` and `sync` each gain an edge to it via `mobile/lib/shared/**` | The only place every asking slice may reach. `colour` is the precedent: a slice of its own that reaches nothing, so the list and the editor both reach it without a cycle | (b) widen `core` to shared widgets: blurs the seam in front of the Rust core. (c) `auth` keeps `confirmStep` and the notes side gets its own, kept alike by a test: two dialogs, which is what this task removes |
| V2 | **One look for the question: two text buttons**, Cancel and the action | Keep asks with flat text buttons, and so does Material 3's dialog; seven of the thirteen questions already do. B063 chose the filled action only to match its siblings ("a question that looks unlike its siblings is a question people read as an error"), which one look serves better | (b) a parameter keeps the auth questions' filled action: no visible change, but the drift becomes an API. (c) filled everywhere: the notes side's seven change instead |
| V3 | The editor's delete forever **asks the list's question** (rows S1-S3) | One act on one note; the list's words say what is lost. The task's own default | Keep the editor's shorter question and fold it as it is |
| V4 | **One panel, `TroublePanel(sentence, onRetry)`**, folding all five: list, labels, editor, devices, passphrase. Its Try again is a `FilledButton` | The five are one shape. Filled is what three use and what the screen's only action takes | Fold the three notes-side panels only; the two auth ones keep their tonal button and their own class |
| V5 | **The core-gone sentence keeps its words**, "Try again" included. One fragment, `coreUnreachable` ("The app could not reach its own core"), and `coreIsGone` built on it; the editor's four "…, so …" sentences build on the fragment | The task's criterion is "the same words as before"; changing them is a product call (see Risks) | Drop "Try again" here: a wording change across ten places, without the maintainer |
| V6 | **Fold-in:** "This device is no longer signed in to the account." (eight exact copies) goes into the same shared words; the labels' three create refusals ("A label needs a name.", '"<typed>" already exists', "Your labels could not be changed. Try again.") go once into `lib/notes/labels/label_words.dart` | Same kind of copy, in files this task already edits, no word changes | Leave the signed-out sentence for a later task |
| V7 | `confirmDeleteForever` **moves to `lib/notes/editor/widgets/confirm_delete_forever.dart`**; the list's file keeps only `confirmEmptyTrash`, renamed `confirm_empty_trash.dart`. ADR-0013 and ADR-0027 `binds:` follow the move | The editor cannot reach the list (the edge runs list → editor); B106 moved `confirm_trash.dart` the same way | Move both into the editor; empty trash is not the editor's |
| V8 | The shared question keeps **B063's name and signature**: `confirmStep(context, {title, message, action})` | One concept, one name; the auth slice already says it | A new name: renames five auth call sites for nothing |
| V9 | `passphrase_screen.dart`'s inline "Remove the passphrase?" **asks through `confirmStep`** | It is a sixth copy of the auth question, and it does not scroll at a large font | Leave it |
| V10 | **Split Part B** into its own task, ordered after `T079`, `F134` and `F133` | Part B edits editor test files three tasks in flight edit; Part A edits none of them. Together the change is about 35 files, near one executor's context and heavy to review | Keep one task: Part B waits, and so does Part A |

What the person sees change (every visible change; nothing else
changes):

| # | Where | Old | New |
|---|---|---|---|
| S1 | Editor, a trashed note, More → Delete forever: the question's body | (none) | "This note is deleted from every device, with its history. This cannot be undone." |
| S2 | the same question, first button | "Keep" | "Cancel" |
| S3 | the same question, second button | "Delete" | "Delete forever" |
| L1 | The six auth questions ("Create a new account?", "Sign out?", "Put this account's keys back?", "Remove this device?", "Revoke this key?", "Remove the passphrase?"): the action button | filled | a text button, as Cancel (V2) |
| L2 | The devices screen's and the passphrase screen's "could not be read" panel: Try again | tonal button | filled button (V4) |
| L3 | The editor's delete forever and "Remove the passphrase?" | cut off at a large font | scroll, as every other question does |

## Analysis

```yaml
the question, at 68bc4230:
  lib/auth/widgets/confirm_step.dart          confirmStep; AlertDialog
    (scrollable), TextButton Cancel, FilledButton action, null -> false
  lib/notes/list/widgets/confirm_delete_forever.dart:41-66   _confirm
  lib/notes/labels/widgets/confirm_label_delete.dart:39-64  _confirm
    both: the same, with a TextButton action
  lib/notes/editor/widgets/confirm_trash.dart:21-53  confirmTrashNotes,
    its own AlertDialog, same shape
  lib/notes/editor/note_editor_screen.dart:1040-1054  inline, no body,
    Keep / Delete, not scrollable
  lib/notes/pictures/attachment_viewer.dart:181-201  _confirmDeletion
  lib/auth/passphrase_screen.dart:124-146  _remove, inline, not scrollable
  callers of confirmStep: account_screen 110, 178; devices_screen 92,
    107; connect_screen 172
  not this shape (out): delete_checked_items_dialog.dart (three answers),
    offer_recovery_kit.dart _AskFirst (null differs from Not now),
    say_why_disabled.dart sayItIsNotBuiltYet (one button),
    devices_screen.dart:79 (a text field), recovery_kit_dialog.dart
the panel:
  notes_list_screen.dart:1091 _Trouble, used 957 and 964
  labels_screen.dart:338 _Trouble (its sentence inside), used 231
  note_editor_screen.dart:1095 _CouldNotOpen (sentence inside), used 647;
    named in doc comments at 318 and 879
  devices_screen.dart:376 and passphrase_screen.dart:373 _CouldNotRead,
    VoidCallback, FilledButton.tonal; used 203 and 231
  not this shape (out): start_screen.dart, opening_screen.dart (error
    colour, a second button), account_screen.dart:312 and
    settings_screen.dart:307 (a ListTile's trailing button)
the sentences: as 10-description.md's inventory
the reach (mobile/doc/slices/*/meta.yml): auth -> core only; editor ->
  core, colour, labels, pictures; labels -> core; list -> core, sync,
  colour, editor, labels, pictures; pictures -> core; sync -> core,
  editor. coreIsGone lives in sync, which only list (other files) and
  app reach
ADRs binding a moved path: ADR-0013 and ADR-0027 bind
  mobile/lib/notes/list/widgets/confirm_delete_forever.dart
the fakes (Part B): 21 decorators, inventory in 10-description.md.
  notes_list_drag_test nests one inside another, so the shared one wraps
  any CoreClient. open_notes_view_test.dart and sync_clock_test.dart say
  in a comment why theirs is a decorator in the file; that reasoning
  (what is held differs per test) is what a settable predicate answers
```

## Implementation Strategy

### Part A

A new slice `shared` (V1), three files:

```yaml
lib/shared/confirm_step.dart:   confirmStep, moved from auth; both
  buttons TextButton (V2); its doc keeps B063's claims (dismissal is no,
  no button takes focus, the content scrolls)
lib/shared/trouble_panel.dart:  TroublePanel({sentence, onRetry}), the
  list's _Trouble's layout, a FilledButton "Try again" (V4); onRetry is
  a VoidCallback, and a caller with a Future wraps it in unawaited
lib/shared/shared_words.dart:   coreUnreachable, coreIsGone =
  '$coreUnreachable. Try again.', signedOut (V5, V6); const strings, so
  each "…, so …" sentence is '$coreUnreachable, so …' and stays const
```

Every notes-side wrapper keeps its words and its doc (why it asks),
and calls `confirmStep` instead of its private `_confirm`. The editor's
`_confirmDeleteForever` keeps its body after the question and asks
through `confirmDeleteForever` (V3, V7). The attachment viewer's
`_confirmDeletion` keeps its doc and its words. Each screen's private
sentence constants go; the switch arms that said them name the shared
constant.

Rejected on the way: a `ConfirmQuestion` widget class (every caller
wants a `Future<bool>`, which a function gives); one words file for
the labels' refusals inside `shared` (only the labels slice says them).

### Part B (to split out, V10)

```yaml
test/support/withholding_core.dart:  WithholdingCore implements CoreClient
  wraps:        any CoreClient, so two can nest
  withholds:    a settable predicate over Command; holds nothing by default
  send:         asks the wrapped core at once; a picked command's answer
                is that answer, handed over only when let through
  holding:      how many answers are held
  letThrough([which]):  hands over the held answers `which` picks (all
                by default), in the order asked, and keeps holding
  releaseOldest():      hands over the oldest held answer
  release():    hands over every held answer and holds nothing more
```

Each decorator in the inventory that this expresses is replaced by it;
one it cannot express without a new mode stays in its file, and the
result names it and why. `mobile/CLAUDE.md`'s exception sentence names
the holding fake beside `fake_core_client.dart`; the two file comments
arguing for a decorator per file are removed with their decorators.

## Files to Modify

### Part A

```yaml
mobile/lib/shared/confirm_step.dart (new, from lib/auth/widgets/):  V1, V2, V8
mobile/lib/shared/trouble_panel.dart (new):          V4
mobile/lib/shared/shared_words.dart (new):           V5, V6
mobile/lib/auth/widgets/confirm_step.dart:           deleted
mobile/lib/auth/account_screen.dart, devices_screen.dart, connect_screen.dart:
  import the shared confirmStep; devices: TroublePanel
mobile/lib/auth/passphrase_screen.dart:   _remove through confirmStep (V9);
  TroublePanel
mobile/lib/auth/widgets/refusal_text.dart:  signedOut
mobile/lib/notes/editor/widgets/confirm_trash.dart:   through confirmStep
mobile/lib/notes/editor/widgets/confirm_delete_forever.dart (new, V7):
  confirmDeleteForever and its doc, moved from the list
mobile/lib/notes/list/widgets/confirm_delete_forever.dart ->
  confirm_empty_trash.dart: confirmEmptyTrash only, through confirmStep
mobile/lib/notes/editor/note_editor_screen.dart:  _confirmDeleteForever's
  question; _CouldNotOpen -> TroublePanel (and the two doc comments
  naming it); _coreIsGone and the two signed-out spellings
mobile/lib/notes/editor/widgets/say_why_disabled.dart:  the four
  "…, so …" sentences on coreUnreachable
mobile/lib/notes/list/notes_list_screen.dart:  _Trouble -> TroublePanel;
  _coreIsGone, _signedOut; the import of the moved question
mobile/lib/notes/list/trash_actions.dart:  _coreIsGone, _signedOut
mobile/lib/notes/labels/widgets/confirm_label_delete.dart:  through confirmStep
mobile/lib/notes/labels/labels_screen.dart:  _Trouble -> TroublePanel;
  _coreIsGone; signed-out arm; create refusals from label_words.dart
mobile/lib/notes/labels/label_sheet_actions.dart:  _coreIsGone, _signedOut;
  create refusals from label_words.dart
mobile/lib/notes/labels/label_words.dart (new):  the three create refusals (V6)
mobile/lib/notes/pictures/attachment_viewer.dart:  _confirmDeletion through
  confirmStep
mobile/lib/sync/sync_words.dart:  coreIsGone and the signed-out arm leave
  for shared_words.dart
mobile/lib/sync/copy_review_screen.dart, sync_screen.dart,
  widgets/set_aside_card.dart:  coreIsGone from shared
mobile/test/shared/confirm_step_test.dart (new), trouble_panel_test.dart (new)
mobile/test/notes/editor/note_editor_screen_test.dart:  the delete-forever
  taps and expectations that named Keep / Delete (S1-S3)
mobile/test/sync/copy_notice_test.dart:  coreIsGone's import
mobile/doc/slices/shared/meta.yml, shared.md (new):  V1, the colour
  page's shape: what it owns, why it is a slice, the edges (none)
mobile/doc/slices/README.md:  the table's row
mobile/doc/slices/{auth,editor,labels,list,pictures,sync}/meta.yml:
  the edge to shared; list's editor edge adds confirm_delete_forever.dart
mobile/doc/slices/auth/auth.md:25-27, mobile/doc/architecture/auth.md:184:
  the question is the shared one, no longer the slice's
doc/adr/0013-deletion-via-tombstone-and-purge.md,
doc/adr/0027-fork-detection-and-resolution.md:  binds: the moved path
  (0013 also confirm_empty_trash.dart); nothing else in either record
```

### Part B

```yaml
mobile/test/support/withholding_core.dart (new)
mobile/test/notes/list/notes_list_drag_test.dart, trash_view_test.dart,
  notes_list_label_test.dart, notes_list_selection_test.dart,
  notes_list_new_note_test.dart, notes_list_screen_test.dart,
  open_notes_view_test.dart
mobile/test/notes/labels/labels_screen_test.dart, label_sheet_test.dart
mobile/test/notes/editor/note_purged_elsewhere_test.dart,
  open_note_editor_test.dart, checklist_editor_test.dart,
  note_checklist_body_test.dart, note_editor_screen_test.dart,
  note_editor_hashtag_test.dart
mobile/test/sync/sync_running_test.dart, sync_clock_test.dart,
  copy_notice_test.dart
mobile/test/auth/account_screen_test.dart, devices_screen_test.dart,
  offer_recovery_kit_test.dart
mobile/CLAUDE.md:  Testing, the exception sentence
```

## Task Checklist

Part A:

1. Check the assumptions below; a broken one is a line in `40-log.md`.
2. The slice: `meta.yml`, `shared.md`, the README row, the six edges.
   `cairn arch check` before any code, to see the registry take it.
3. `shared_words.dart`; every spelling of the two sentences takes it.
   Claim: `grep -rn "could not reach its own core\|no longer signed in to the account" mobile/lib`
   shows one line each.
4. `confirmStep` into `shared`; every question in the Analysis asks
   through it; the move of `confirmDeleteForever` (V7) and the ADR
   binds. Claims: the editor's question has S1-S3's words; every other
   question's words are unchanged; dismissing any is no.
5. `TroublePanel`; the five panels use it. Claim: each screen shows
   the sentence it showed before.
6. `label_words.dart`; both label files take it.
7. The shared widgets' own tests, in `test/shared/`: the question
   answers yes only on its action, scrolls at a large text scale; the
   panel calls its retry once per tap.
8. Docs: the slice pages, `auth.md`'s paragraph, the editor's doc
   comments naming `_CouldNotOpen`.
9. Product checks, below.

Part B:

1. `withholding_core.dart`.
2. File by file, replace the decorator; run that file before the next.
   Claim: no test's title, assertions or expected values change; only
   its arrangement (which class, which call releases).
3. `mobile/CLAUDE.md`'s exception sentence.
4. Product checks, below.

## Boundaries

- **No sentence's words change** except S1-S3. Tests keep spelling
  the sentences out literally; a test that imports a constant to
  assert on it cannot see a wording change. `copy_notice_test` already
  imports `coreIsGone` and only changes where from.
- **No look changes** except L1-L3.
- **Out of scope:** the dialogs and panels marked "out" in the
  Analysis; `start_screen.dart`'s and `opening_screen.dart`'s stopped
  states; the editor's lock sentences for a refused read or a write not
  stored ("This note could not be saved, …", "This device is no longer
  signed in, so …"), which are other words.
- **The flows around each question stay**: `connect_screen.dart`'s
  `_asking` flag, the editor's messenger and route taken before the
  question and its pop rules (`_confirmDeleteForever`'s doc),
  `trash_actions.dart`'s confirm callbacks, the attachment viewer's
  "chosen before the question".
- **`shared` reaches nothing**: no `CoreClient`, no `Failure`; a screen
  decides which sentence to say, `shared` only spells it.
- **ADR records**: only the `binds:` lines of 0013 and 0027.
- **Part A edits no test fake; Part B edits no file in `mobile/lib`.**
- **Part B**: `FakeCoreClient` and `core_harness.dart` do not change;
  the answering fakes (`_Core`, `_Checklist`, their `caretFor`) are
  T079's and stay; `golden_path.dart` replays recordings and is not a
  fake.

## Definition of done

Product checks (`doc/toolbox.md`):

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
cairn adr check
```

`mobile/tool/golden_path_check.py` taps "Create account" by its label,
which does not change; running it is the lead's call (L1 changes that
button's look).

Assumptions about the tree at `68bc4230`, for the executor to check:

- The two sentences are spelled exactly where `10-description.md`'s
  inventory says and nowhere else in `mobile/lib`.
- `confirmStep` is called only from `account_screen.dart`,
  `devices_screen.dart` and `connect_screen.dart`.
- No test finds a confirm dialog's action by `FilledButton`, nor a
  panel's Try again by `FilledButton.tonal` (`grep -rn
  "FilledButton" mobile/test/auth` finds nothing).
- The editor's delete-forever question is tapped by
  `note_editor_screen_test.dart` (1660-1700 and the `TextButton,
  'Delete'` taps that follow a Delete forever) and by no other test.
- `cairn arch check` reports no findings before the change.
- Part B: every decorator in the inventory asks its wrapped core at
  once and delays only the answer.

## Shared with tasks in flight

```yaml
F134 (executing, # picker in a checklist row):
  mobile/lib/notes/editor/note_editor_screen.dart - F134 the picker;
    Part A _confirmDeleteForever, _CouldNotOpen, the sentence constants.
    Different members; a textual merge
  mobile/test/notes/editor/note_editor_hashtag_test.dart - Part B
    (_CreateHeld, _MatchingHeld)
T062 (review, notes list):
  mobile/lib/notes/list/notes_list_screen.dart - T062 a log line in
    open_notes_view.dart's catch and the screen's tests; Part A the
    panel and the constants
  mobile/test/notes/list/notes_list_selection_test.dart - Part B
  T062 lands first; it changed no wording and named this task its owner
T079 (being prepared, editor fakes answer the caret):
  open_note_editor_test.dart, checklist_editor_test.dart,
  note_checklist_body_test.dart - Part B only. T079 changes the
  answering fakes, Part B the holding decorators beside them
F133 (prepared, checklist drag):
  mobile/test/notes/editor/note_checklist_body_test.dart - Part B (_Gate)
docs: mobile/doc/architecture/editor.md - F134, T079 and F133 edit it;
  Part A does not, unless a doc comment's rename reaches it (it names
  _confirmDeleteForever, which keeps its name)
```

**Order against T079: T079 first**, for Part B. T079 is small and
test-only and corrects assertions in the three editor test files;
Part B's claim is that no assertion changes, which is easy to show
against a suite T079 has settled and muddled if T079's corrections
land in the middle of it. Part A shares no file with T079 and can land
in either order. Part B also waits for F134 and F133, or leaves their
test files to a last commit after them.

## Risks

- **"Try again" on a stopped core.** `coreIsGone` tells the person to
  try again; B153's plan and `mobile/doc/architecture/editor.md`
  (1234-1236) say nothing in the app starts a stopped core again. This
  task keeps the words (V5) and makes the change one line; whether to
  make it is the maintainer's.
- **A screen said the sentence through a path the grep misses**, such
  as a sentence built at run time. Shows as a test that spells the
  words failing, or a grep hit after the change.
- **The look rows are judged by eye.** L1 and L2 are the maintainer's
  to see; the result says where to look (the account screen's Sign
  out, the devices screen offline).
- **The editor's question and the trash's now share one function.** A
  test of the trash's delete forever finding `TextButton,
  'Delete forever'` and one of the editor's finding `TextButton,
  'Delete'` meet each other's words; a red test there is the intended
  S3, not a fault.
- **Part B, a decorator with a rule of its own** (`_HeldReply` holds
  one command once; `_HoldingPass` takes a fresh gate per pass;
  `_MintAfter` an outside future). Forcing it into the shared fake
  would change its test's arrangement beyond a rename; the rule in the
  strategy lets it stay, named.
- **Part B, timing.** The list copies hold every answer on one
  completer, so a command sent after `release()` still answers a
  microtask later; the shared fake answers it at once. A test that
  depended on that hop shows as a red test after a `release()`.

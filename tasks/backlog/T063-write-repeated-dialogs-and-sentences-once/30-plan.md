# T063 plan: one question, one panel, one sentence

The work is in `mobile/lib`: the question, the panel, the sentences.
The tests' holding fake was split out on 2026-10-09 and is `T117`.
The two touch two test files in common, at different lines (Shared
with tasks in flight).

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
```

## Implementation Strategy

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

## Files to Modify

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

## Task Checklist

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
- **No test fake changes**: the holding decorators are `T117`'s,
  the answering fakes `T079`'s.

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

## Shared with tasks in flight

```yaml
at 3d04d23a: F134 and T062, which shared mobile/lib files with this
  plan at 68bc4230, have both landed. No task in flight edits a file
  this plan names
docs: mobile/doc/architecture/editor.md - T079 and F133 edit it; this
  task does not, unless a doc comment's rename reaches it (it names
  _confirmDeleteForever, which keeps its name)
T117 (the holding fake):
  mobile/test/notes/editor/note_editor_screen_test.dart - this task the
    delete-forever taps (S1-S3); T117 the _Gate decorator
  mobile/test/sync/copy_notice_test.dart - this task coreIsGone's
    import; T117 the _HeldReply decorator
  different lines; a textual merge, either may land first
```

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

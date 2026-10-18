# Plan — B192

## Open to veto

| # | Default | Why | The other choice |
| --- | --- | --- | --- |
| V1 | The editor **screen** listens to `widget.core.events` and acts on `CoreEvent_LabelsChanged`; the subscription is cancelled in `dispose` | The picker's state (`_askedFor`, `_asks`, `_pickerRows`) is the screen's; `notes_list_screen.dart` listens the same way; `OpenNoteEditor._raised` is about the note's own `NoteChanged` | `OpenNoteEditor` hears the event and notifies the screen: more code in a 2400-line class for one call |
| V2 | On the event, call the existing `_reaskForTheToken`: forget the token asked, ask only if a `#token` is under the caret now | One path for every re-ask; forgetting the token is what keeps a `#` reopened on the same token from showing rows from before the change | Ask only while a `#` is open and keep `_askedFor`: a caret that leaves `#wo` and comes back still shows the stale rows |
| V3 | The rows drawn stay until the new answer lands; an older ask's late answer never replaces it (`_asks`, B084's V4) | No flicker; a stale row for a moment is still a real label, and its pick is handled (`labelIsGone`) | Clear the rows until answered: flicker on every pass that moved a label |
| V4 | The create's and the label sheet's own re-asks stay | A create refused as in use, or not answered, raises no `LabelsChanged`; removing them is a refactor outside the fix. A create the core took now asks twice: one extra local read | Drop them and rely on the event alone |
| V5 | Grounded on the old client, whose editor session watched the label index and redrew the picker live; Google Keep was not checked on a device | "Old client features are never dropped"; Keep syncs labels live everywhere else it shows them | Hold the task until Keep's picker is checked under a rename on another phone |
| V6 | The event is not filtered by who raised it: a label the picker itself created also triggers the re-ask | `LabelsChanged` carries no origin (application-api.md); filtering would need one | Add an origin to the event: a core and binding change for nothing the person sees |

## Analysis (main 488d77c4)

```yaml
the picker (mobile/editor), note_editor_screen.dart:
  138-148   _pickerRows, _askedFor, _asks: the picker's state
  169-192   initState: listeners on focus, body and editor; no event
            subscription (the editor's OpenNoteEditor holds its own,
            open_note_editor.dart:111, for NoteChanged only, 1417)
  201-215   dispose
  436-447   _underCaret: null when the note takes no edit, else the
            token under the collapsed caret of the body or the focused
            row
  473-477   _askWhenTheTokenChanged: asks only when the token differs
            from _askedFor
  483-489   _askAbout: sets _askedFor, numbers the ask, draws the
            answer only if no later ask went out
  494-505   _create: re-asks in `finally`
  595-617   _openLabels: re-asks when the sheet closes
  619-628   _reaskForTheToken: _askedFor = null, then asks if a token
            is under the caret
open_note_editor.dart:2119  labelsMatching: refused -> [], no answer
  -> the editor locks (_inTrouble); the screen draws [] either way
the event:
  core application/messages.rs:1255-1267 and application-api.md
  "LabelsChanged is a comparison": no payload, no origin; raised before
  a label command's reply, and after a pass step's views and open notes
the only listener in lib/: notes_list_screen.dart:216 (_heard)
tests: test/notes/editor/note_editor_hashtag_test.dart drives the real
  screen over FakeCoreClient (test/support, T117); _Account answers
  LabelsMatching from `matching` or by filtering `onFile`;
  FakeCoreClient.raise (fake_core_client.dart:212) is "an event nobody
  asked for"; WithholdingCore passes events through
  (withholding_core.dart:79)
```

## Implementation Strategy

The screen subscribes to `widget.core.events` in `initState`. On
`CoreEvent_LabelsChanged` it calls `_reaskForTheToken()` (unawaited);
every other event is ignored. `dispose` cancels the subscription
before the focus nodes are disposed, since `_underCaret` reads them.

Nothing else changes: the ask goes through `_askAbout`, so the
ordering rule, the refusal and the lock are the keystroke path's.
`_underCaret` already returns null on a locked or trashed note, so
the event asks nothing there.

Rejected: a timer or a poll (the event exists); reading `Labels` and
filtering in Dart (B084 moved the match into the core); a listener in
`OpenNoteEditor` (V1).

## Files to Modify

```yaml
mobile/lib/notes/editor/note_editor_screen.dart:
  the subscription, its handler, its cancel; the doc comments of
  _bodyChanged/_reaskForTheToken say the event is a reason to re-ask
mobile/test/notes/editor/note_editor_hashtag_test.dart:
  the tests below; _Account may need its answers changeable mid-test
mobile/doc/architecture/editor.md:
  "The `#` picker decides no name's sameness", the `asked:` line:
  LabelsChanged re-asks the token under the caret
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Write the tests; see each fail at 488d77c4.
3. Add the subscription, handler and cancel.
4. Update the doc comments and `editor.md`.
5. Run the Definition of done's checks.

Claims the tests must prove (the executor picks the mutation each is
seen red against):

- With `#wo` under the caret in the body, a `LabelsChanged` after a
  rename draws the new name with no keystroke; after a trash, the row
  leaves; after a new matching label, it joins.
- The same holds for a `#token` in a checklist item.
- A late answer to an ask made before the event never replaces the
  rows the event's ask drew.
- With no `#token` under the caret, the event sends no
  `LabelsMatching`; a `#` then reopened on the token asked before is
  asked again.
- An event after the screen is gone sends nothing and throws nothing.

## Boundaries

- **B192 does not touch how labels merge.** B235 (core, in progress)
  changes how a rename and a trash of one label merge; nothing under
  `core/` changes here, and no test here asserts a merge outcome.
- No change under `core/`, `mobile/lib/core/` or
  `mobile/packages/keepclone_core/`: the event and `LabelsMatching`
  exist as they are.
- `OpenNoteEditor` (`open_note_editor.dart`) is not changed: its
  `_raised` stays about `NoteChanged`, and `labelsMatching` keeps its
  refusal and lock handling.
- `_askAbout`'s ordering rule, `_create`'s and `_openLabels`' re-asks
  (V4), and the picker widget `inline_label_picker.dart` stay as they
  are.
- The note's label chips (`NoteLabelChips`) are not part of this: they
  follow the note's own read.
- The notes list's listener (`notes_list_screen.dart` `_heard`, its
  deferral under a covering route) is not changed.
- Nothing a person can do is added (v2.1): the picker only shows what
  it would show after one more keystroke.

## Definition of done

Product checks:

```sh
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

Assumptions about the tree (check before the first edit):

- `CoreEvent_LabelsChanged` is heard in `mobile/lib/` only at
  `notes_list_screen.dart:216`.
- `NoteEditorScreen` holds no subscription to `core.events` today.
- `_underCaret` returns null whenever `_editor.acceptsEdits` is false.
- `FakeCoreClient.raise` reaches the screen's listener through
  `WithholdingCore` as well as directly.
- `core_bindings.dart` re-exports `CoreEvent` and
  `CoreEvent_LabelsChanged`, so the screen's `show` list can name
  them without a new import.

## Risks

- **A pass that moves labels while a create is out** re-asks twice;
  the `_asks` counter keeps the later answer. A test drawing an
  earlier answer last would show the rule broken.
- **The subscription outliving the screen** would read a disposed
  `FocusNode`; the "after the screen is gone" claim is what shows it.
- **Focus while the label sheet is open**: if the body keeps the focus
  under the modal sheet, the event would re-ask under it. Harmless
  (rows drawn under a sheet), but a test opening the sheet would show
  it.

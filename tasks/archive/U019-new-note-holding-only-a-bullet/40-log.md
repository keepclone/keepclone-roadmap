# Log — U019

- 2026-10-10 the question written down from main `7a590648` (what the
  app does today, the old client, the Keep check, the work under each
  outcome). Held in backlog. The whole task is one question for the
  maintainer; the preparer's expectation: "(a), with the list
  discarded. Keep stores markers as plain text. That is my expectation,
  not a check." The lead opened RFC021 on it, with the maintainer as
  required reviewer; it blocks this task.
- 2026-10-17 lead: the maintainer ran the Keep check and accepted
  RFC021 option a: "* " becomes "•"; "* ", "- " and "1. " keep the
  note; a new checklist of empty items is discarded. All as this app
  does today, so the task is the doc pass under (a). Description and
  plan updated, components mobile only, ease 7 -> 9, ai_confidence
  3 -> 5. Stays at backlog, ready to prepare for ready.
- 2026-10-18 executed under (a) on branch
  `doc/U019-new-note-holding-only-a-bullet`, cut from `efe947c0` as the
  lead's brief said. The plan's assumptions, each checked on that tree:
  - the discard is decided only in `open_note_editor.dart` leave(),
    `_holdsNoWords` and `_readHoldsNothing`: held (grep of mobile/lib;
    the only other hit is the snackbar text in note_editor_screen.dart).
  - "• " is written only by the core: held (no Dart file writes it; the
    one Dart hit is a doc comment in open_note_editor.dart).
  - no message carries `Note::is_empty` to a shell: held (messages.rs
    has no is_empty or blank on Note; model.rs:748 is the only read).
  - the shell has no new-list entry: held (notes_list_screen.dart has
    one FAB, "New note").
- The plan's other file, `10-description.md` ("Decided" under Context,
  the open question removed), was already done by the lead on
  2026-10-17; not touched again.
- 2026-10-18 lead, review round 1: exit back (1 finding) with a signal. The reviewer found the doc's claim about the old client false: frontend stores markers as text and kept such a note (frontend/lib/notes/domain/note_content.dart:43-47, note_editor_style.dart:417-423). Not an RFC: no user affected, no rule broken; the lead reworded the Goal and criterion 1 to "Keep and the old client keep it too, and why" (the lead's decision). Executor resumed to fix editor.md and its commit message. Reviewer ran every check.

## Review round 1

- Finding: editor.md said the old client discarded a note holding only
  "• ". Confirmed false before the fix: `_holdsText`
  (frontend note_content.dart:43-47) trims the plain text, and "• "
  trims to "•"; frontend/doc/architecture/editor.md says a marker is
  text on the line. The claim came from B121's result, which I did not
  check against the frontend in round 0.
- Fixed: the paragraph now says Keep and the old client keep such a
  note too, and why the app cannot judge it empty. The commit was
  amended (body corrected, footer kept): tip `a45bedfd` -> `8d3a6706`.
- 2026-10-18 lead, review round 2: exit accept (0 findings), tip 8d3a6706; reviewer ran every check.

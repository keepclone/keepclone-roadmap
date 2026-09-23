# B073 — plan

## Analysis (main 72033c8)

- `notes_list_screen.dart:434-466`: `_readLabels` stores the answer and
  sets `_showing = _renamed(_showing, labels)`; `_renamed` retitles a
  label destination found by id and otherwise returns it unchanged — a
  trashed label is found (and kept), a purged or merged one is not
  (and kept). `_readLabels` runs at start, on every drawer open
  (`:755`) and after `_theLabels` returns (`:485-488`).
- `_show(destination)` (`:709`) is the one way a destination changes:
  `setState` then `OpenNotesView.showAnother`.
- The old client (`notes_list_cubit.dart:116-126`) went home when
  `nameOf(labelId)` answered null — trashed, purged or merged — and
  said nothing.
- `CoreEvent` carries no labels event; `LabelsScreen` re-reads after
  each write because of that (`labels.md`, "Every write re-reads").
- Neither F119 nor F121 touches `_readLabels` or `_renamed`; F121 adds
  `_theSettings` below `_theAccount`, F119 rewrites `_body`.

## Strategy — open to veto

| Fork | Default | Alternative |
| --- | --- | --- |
| What tells the list | the `Labels` answer it already reads; gone = id absent, or present with `trashed` | a list of removed ids popped from the labels screen: misses the other device |
| Other device | at the next `Labels` read (drawer open, return from labels) | re-read `Labels` on each `ViewChanged` under a label view (F118 V12 rejected it); or a core `LabelsChanged` — the candidate below |
| Home, or a word | home, silently (the old client; Keep returns to Notes) | stay and say "label deleted" |
| A label restored before closing | stays: only the answer on return counts | — |

The drawer all three tasks leave is drawn in B071's plan (SC).

## Checklist and files

1. `notes_list_screen.dart`: after a `Labels` answer, a label
   destination whose id is absent or `trashed` is replaced by
   `NotesDestination.notes` through `_show`, so the view is re-opened
   under the notes filter; a present, untrashed one is retitled as now.
2. `notes_destination.dart`: the `emptySentence` comment no longer says
   a gone label is not special-cased.
3. Tests in `notes_list_screen_test.dart` (below).
4. Docs: `notes-list.md` ("One screen, several destinations", the
   sentence on a label that stops existing), `labels.md` ("Deleting a
   label", last paragraph) — both say the list goes home, and when.

## Load-bearing tests (each seen red first; the mutation to repeat)

- "trashing the label on view sends the list home on return": title
  `Notes`, the view re-opened under `ViewFilter.notes()`, the drawer
  marking Notes — drop the go-home.
- "deleting it for good does the same" — go home only on `trashed`.
- "deleting another label leaves the view where it is" — go home on
  any label gone or trashed.
- "a label trashed elsewhere sends its view home when the drawer
  opens" — go home only on return from the labels screen.
- "a label renamed there is the title on return" stays green.

## Boundaries

- `_readLabels`, `_renamed` (or what replaces it), `notes_destination`'s
  comment, the list test, and the two doc paragraphs. Nothing in the
  labels screen, the drawer, the editor, settings, core or `frontend/`.
- No new read of `Labels`: the three moments stay the three there are.
- A name is never compared: the destination is matched by id only
  (ADR-0018).

## Definition of done

```sh
cd mobile && fvm dart format .      # no changes
cd mobile && fvm flutter analyze    # no issues
cd mobile && fvm flutter test       # all green
grep -rn "not special\|not sent back\|Nothing in <name>" mobile/lib/notes/list mobile/doc/architecture   # nothing
```

## Core task candidate (not filed)

**Raise an event when the account's labels change.** A payload-free
`CoreEvent.labelsChanged`, as `statusChanged` is, on a label created,
renamed, trashed, restored, purged or merged — here or pulled. It would
send a view home the moment another device deletes its label, and let
the drawer and the labels screen stop re-reading on a schedule.

## Risks

- Lands second (after B072, before B071); its hunk is inside
  `_readLabels`, which neither sibling branch touches.
- Going home from inside a `Labels` read while a destination switch is
  in flight: the last one asked for must win (`showAnother` records
  it); a drawer tap on a label just trashed elsewhere is the case.

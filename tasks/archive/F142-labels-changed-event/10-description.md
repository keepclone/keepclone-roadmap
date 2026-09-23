# Raise an event when the account's labels change

# Abstract

No core event says labels moved: a view on a label deleted elsewhere
goes home only at the next `Labels` read, and screens re-read per open.

# Context

```yaml
core/crates/keepclone-core/src/:
  application/messages.rs:774-777  StatusChanged: payload-free precedent
  application.rs:203-226   write_and_follow: views, open note, status
  application.rs:234-254   pass: views, notes, notices, status
  application/sync.rs:273-281  transferred: arrivals after the notes,
                               before the status
  application/sync.rs:289-307  restate: raise only when it moved
  account/labels.rs        create, rename, trash, restore, purge
core/crates/keepclone-sync/src/account_records.rs:235-260
                           keep_labels: a pass's own merge and purge repair
mobile/lib/notes/list/notes_list_screen.dart:
  :147-172  _readLabels: "the core raises no event for labels"
  :143, :212, :573  re-read at start, back from labels, drawer open
mobile/lib/notes/labels/labels_screen.dart:92  re-read on open
```

`B073` named it: `CoreEvent::LabelsChanged`, no payload; the shell asks
`Labels`. Five label commands write here; a merge only arrives pulled
(two devices creating one name, collapsed by `keep_labels`).

**A message change: bindings regenerate, so it runs alone**, after
`B076`. Consumed unchanged: `sync_running.dart:91` switches with a
`default`; the editor and `OpenNotesView` filter by type. The web
client links no core (`frontend/`'s wasm is drift's;
`core/bindings/wasm` exports crypto and storage, no `CoreEvent`).

# Goal

A shell learns the labels moved when they move, from either side, and
the list leaves a deleted label's view without waiting for the drawer.

# Acceptance Criteria

- Core tests via `dispatch`, red first: at most one `LabelsChanged` per
  command or pass, raised exactly when the account's label entries
  differ from what was last announced.
- A pass that moves a label raises one, after every `ViewChanged` and
  `NoteChanged` and before `NoticeRaised` and `StatusChanged`; a pass
  moving none raises none, whatever else it pulled.
- Each of the five label commands raises one when it moves the labels;
  a refused one, and every note command, raises none.
- Mobile (widget tests): with the list in view, a label trashed or
  purged elsewhere sends its view home on the event, drawer shut; an
  event under a covering route is acted on when the list is back, so a
  label trashed and restored on the labels screen keeps its view.
- `application-api.md` names it and its place in the order;
  `notes-list.md` and `labels.md` stop saying no event exists; bindings
  regenerated; gates clean.

A follow-up, not here: the drawer's, labels screen's, `F129` sheet's
and `#` picker's per-open `Labels` reads giving way to the event.
`B081` (a merged label's view follows its survivor) is untouched.

# Evidence

The lines above at `5b6e62a`; `B073`'s `30-plan.md` and `50-result.md`.

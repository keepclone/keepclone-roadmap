# Follow a merged label's view to its survivor instead of going home

# Abstract

A sync merging the label on view into a same-named one sends the list
home: `Labels` omits merged ids, so a merge reads as a purge. `Labels`
names each label's aliases, and the list follows its view to the
survivor under the survivor's name.

# Context

```yaml
core/crates/keepclone-core/src/:
  application/labels.rs:21-40, :136-144  Labels drops Merged, Purged
  application/labels.rs:64-87  rename into a taken name is refused
  application/messages.rs:1423 Label { id, name, trashed }
  application.rs:482-531, :543-563  the view's filter resolves
                               (resolve_carried), so it still fills
core/crates/keepclone-sync/src/account_records.rs:235-260
                             keep_labels: a pull collapses active labels
                             sharing a name; the lowest id survives
core/crates/keepclone-document/src/account/labels.rs:137, :322
                             resolve (transitive), collapse
mobile/lib/notes/list/notes_list_screen.dart:
  :156-191  _readLabels, _kept: an id absent from Labels -> home
mobile/doc/architecture/labels.md:117-124  the merge limit, named
```

A merge only arrives pulled: two devices each create "work" offline.
On the device whose id lost, the drawer lists the survivor and the open
view keeps its cards (the core resolves the alias), but the next
`Labels` read finds the id absent and goes home (`B073`). ADR-0018: "An
id always resolves" — the core honours it, the shell cannot see it.
Keep has no merges; the old client went home too. It is a known limit
the shipped app has, so it is fixed now rather than after `F117`.

Decided (defaults under "open to veto" in `30-plan.md`): shape A —
each `Label` in the `Labels` answer carries `aliases`, the merged ids
that resolve to it. Shape B (the view reports the label it resolved
to) is rejected: a pulled merge need not move a card, so no
`ViewChanged` fires and B needs a channel of its own.

A message change: bindings regenerate, so it runs alone, after `B087`.

# Goal

A view on a label that merges away stays open, on the survivor, under
the survivor's name, without a word.

# Acceptance Criteria

- Core, through `dispatch`: after a pulled merge, the `Labels` answer
  lists the survivor once, its `aliases` naming the losing id; a
  purged id is in no entry's `aliases`; a label no merge touched
  carries none.
- Mobile widget tests: a view on the losing id, after the merge is
  read, is titled with the survivor's name, the drawer marks the
  survivor, and no view is re-opened; a view on an alias whose
  survivor is trashed, and a purged label's view, still go home
  (`B073`).
- `application-api.md`, and `labels.md` and `notes-list.md` under
  `mobile/doc/architecture/`, say a merged label's view follows its
  survivor.
- Core and mobile gates clean; bindings regenerated.

# Evidence

The lines above at `ccc4f46`; `B073`'s result; `ADR-0018`
("Same-named labels merge by alias").

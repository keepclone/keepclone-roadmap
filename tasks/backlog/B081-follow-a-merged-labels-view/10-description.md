# Follow a merged label's view to its survivor instead of going home

# Abstract

A sync merging the label on view into a same-named one sends the list
home: `Labels` omits merged ids, so a merge reads as a purge.

# Context

```yaml
core/crates/keepclone-core/src/:
  application/labels.rs:21-23, :137-144  Labels drops Merged, Purged
  application/labels.rs:64-87  rename into a taken name is refused: a merge
                             is two devices' labels converging
  application.rs:490, :509   the view's filter resolves (resolve_carried,
                             :532-552), so `carries` still fills it
mobile/lib/notes/list/notes_list_screen.dart:
  :167-184  _kept: a label view whose id is absent from Labels -> home
```

ADR-0018: "An id always resolves." The core honours it for the view;
the shell cannot, as `Labels` names no alias. `B073` chose home for
"absent". The old client went home too: no regression, so after `F117`.

Open fork, the core's answer:
- A: `Labels` carries aliases (merged ids beside their survivor), and
  `_kept` follows them.
- B: the view reports the label its filter resolved to; the shell
  re-titles from that. Either is a message change: runs alone.

# Goal

A view on a label that merges away stays open, on the survivor.

# Acceptance Criteria

- A core test through `dispatch`: same-named labels merge; the losing
  id's view keeps its cards and the chosen answer names the survivor.
- A mobile widget test: a view on the losing id stays, under the
  survivor's name; a purged label's view still goes home (`B073`).
- Core and mobile gates clean; bindings regenerated.

# Evidence

The lines above at `8b8dcf1`; `B073`'s result; `ADR-0018`.

# Let the # picker's search ignore accents as the old client did

# Abstract

The `#` picker lists labels by lower-cased substring only, so `#zurich`
does not list "Zürich"; the old client's picker folded accents and `ß`.

# Context

```yaml
mobile/lib/notes/editor/widgets/inline_label_picker.dart:65-71
  _matches: name.toLowerCase().contains(token.toLowerCase())
frontend/lib/notes/domain/label_index.dart:129-137 (reference)
  matching -> nameContains (name_order.dart:61, foldName :80);
  the # picker used it (hashtag_label_picker.dart:165, 214)
core/crates/keepclone-core/src/application/name_order.rs:39
  fold_name, the same fold ported; pub(super)
```

A display search, not the identity fold: `B076` (ready) keeps `_matches`
and moves sameness to the core (trap at `application-api.md:860`).
`F129`'s plan rejected a Dart accent fold as a second fold beside
`name_order`'s, and mobile has no `diacritic` package.

Open: a core answer (labels matching a token) or `fold_name` exposed —
a message change either way; and whether `F129`'s sheet filter follows.

# Goal

A `#` search lists every label containing the token with case, accents
and `ß` folded, with no second fold written in Dart.

# Acceptance Criteria

- With "Zürich" on file, `#zurich` lists it; with "Straße", `#strasse`.
- The Create offer is whatever `B076` left it.
- No `toLowerCase().contains` in `mobile/lib` decides a label search.
- The mobile gates (and core's, if touched) in `CLAUDE.md` are clean.

# Evidence

- `inline_label_picker.dart:69`; `label_index.dart:135-137`
- `F129`'s `30-plan.md`, "Rejected"; found preparing `B076` (2026-09-23)

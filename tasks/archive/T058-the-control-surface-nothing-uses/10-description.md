# Use the control surface a coloured note needs, or drop it

# Abstract

`controlSurfaceOf` computes the fill a control wears on a coloured
note, nothing calls it, and the contrast ceiling its comment claims is
asserted by no test.

# Context

```yaml
mobile/lib/notes/list/theme/note_palette.dart:130
  static Color controlSurfaceOf(Color noteColour, ColorScheme colours)
  - no call site in mobile/lib or mobile/test
```

`F112`'s log records it as written for `F118`'s colour sheet: the fill
a control wears when it sits on a note that carries a colour. The
comment states an alpha and a contrast ratio against the Fog swatch,
and nothing checks either.

Dead code with a numeric claim is the worst of both: a later reader
trusts the number, and the first caller inherits it unverified.

# Goal

The function has a caller and a test, or it is not there.

# Acceptance Criteria

- Either `F118`'s colour sheet uses it and a test asserts the contrast
  it claims, or it is removed and `F118` writes what it needs when it
  needs it.
- The decision is taken with `F118`'s plan in hand rather than in the
  abstract.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F112`'s `50-result.md` Follow-up and `40-log.md` — named as a known
  gap, meant for `F118`
- `mobile/lib/notes/list/theme/note_palette.dart:130`
- `ADR-0033` — the note's colour and how it is rendered
- `F118` — the unit that would use it

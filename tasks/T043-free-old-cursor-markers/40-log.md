# Log — T043

## Preparation

- The fork in the meta (a release command, or the session dropping a
  superseded anchor) closed on reading: the core already keeps the
  caret an edit answers one per open note (`drop_answered`), and the
  shell already keeps only its newest token. The hold mirrors that; no
  message changes shape.
- A doc comment on `messages.rs` is copied into the generated Dart
  (`messages.dart` under `mobile/packages/keepclone_core`), so keeping
  `HoldCaret`'s and `NoSuchAnchor`'s docs true costs a regeneration.
  `D040` is the backlog task about warning of this.
- The memory cost was estimated from the code at about 180 bytes per
  held anchor (arithmetic in `30-plan.md`); the measurement in phase 1
  confirms it with the existing `keystroke_over_a_session` file.
- The acceptance criteria were left as written: they already allow
  either fork and ask for the measurement.

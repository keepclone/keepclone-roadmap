# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

Delete the inner Provider<LabelRepository>.value registration in
_SignedInApp (frontend/lib/app.dart) and keep the outer one wrapping
MaterialApp. Extend the existing comment to say the outer MultiProvider is
where cross-route dependencies belong, so the next reader does not have to
guess which registration is load-bearing. Verify by opening NoteEditorScreen
as a pushed route in a widget test. Run `fvm flutter analyze` and `fvm
flutter test`.

# Analysis

Position 17 of 34 in the v1 execution order.

Two minutes, and it removes a coin flip for whoever next edits app.dart -
which F003 will.

# Task Checklist

- [ ] Delete the inner Provider<LabelRepository>.value registration in
      _SignedInApp (frontend/lib/app.dart) and keep the outer one wrapping
      MaterialApp.
- [ ] Extend the existing comment to say the outer MultiProvider is where
      cross-route dependencies belong, so the next reader does not have to
      guess which registration is load-bearing.
- [ ] Verify by opening NoteEditorScreen as a pushed route in a widget test.
- [ ] Run `fvm flutter analyze` and `fvm flutter test`.

---

This plan was derived from the legacy roadmap's execution prompt and
ordering rationale. Refine it against the code before moving the task to
in-progress.

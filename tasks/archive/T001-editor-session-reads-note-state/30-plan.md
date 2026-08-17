# Analysis

Position 20 of 34 in the v1 execution order.

Directly downstream of U001: watching the repository is what closes the note
half of the same defect.

Depends on U001. Verify each is done before starting; if one is not, say so
rather than working around it.

# Task Checklist

- [ ] Stop EditorSession mirroring note state.
- [ ] Have updateTitle, togglePinned and toggleArchived either await
      reloadNote() or - better - watch the note through the note domain's
      service (`T016` puts one in front of the repository), so the
      session is a view of the database rather than a fork of it.
- [ ] The two bugs to remove: updateTitle invents its own DateTime.now() for
      updatedAt, and the toggles do not update it at all, in a field the
      notes list sorts by.
- [ ] Run `fvm flutter analyze` and `fvm flutter test`.

---

This plan was derived from the legacy roadmap's execution prompt and
ordering rationale. Refine it against the code before moving the task to
in-progress.

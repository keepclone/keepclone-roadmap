# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

Stop EditorSession mirroring note state. Have updateTitle, togglePinned and
toggleArchived either await reloadNote() or - better - watch the note, so
the session is a view of the database rather than a fork of it. `T016`
lands first and gives EditorSession services rather than repositories, so
the stream comes off the note domain's service; nothing else about this
changes. The two bugs to remove: updateTitle invents its
own DateTime.now() for updatedAt, and the toggles do not update it at all,
in a field the notes list sorts by. Run `fvm flutter analyze` and `fvm
flutter test`.

# Log — D016

- 2026-10-10 preparer: device B needs no sync of its own before opening
  the note. The F112 review read it as missing one, but `Command::Open`
  already runs the bootstrap pull (`application/session.rs` `open`). The
  sync that is missing is the first device's: without it the pull
  brings nothing and `OpenNote` is refused `NoSuchNote`.
- 2026-10-10 preparer: none of D021, D034, D037, `golden_path_check.py`
  or the live tests runs a second device against the app, so nothing in
  the task's scope was already done.
- 2026-10-10 executor: the plan's assumptions held on 17dc452d.
  `second_device.rs` sent Enrol, Open, OpenNote, Edit, SyncPass;
  `measure.dart`'s `runSecondDevice` is the only caller and passes
  `KEEPCLONE_NOTE_ID`; `OpenView`/`ViewCount`/`ViewWindow` answer `Card`s
  with `id` and `title`; the key dialog shows Server, API key and
  Recovery code, and the code worked as `KEEPCLONE_SECRET`. Only the
  row's lines moved: 900-930 rather than 866-896.
- 2026-10-10 executor: the risk "the view is empty right after the
  bootstrap" did not happen: the Notes view listed every synced note.
  Open answers `Opened` even when its first pull did not complete, so
  the title path stops on a non-completed pull with its own sentence
  rather than calling the title wrong.
- 2026-10-10 executor: the first device run's stop sentences read
  `(1 notes there)` and showed escaped double quotes, because `main`
  prints the error with `{:?}`. Reworded to `(the list holds 1)` and
  single quotes; the id path's sentences are unchanged.
- 2026-10-10 executor: the key's characters `0`/`O` and `l`/`1` are
  ambiguous in the dialog's font on a screenshot. `uiautomator dump`
  gives the dialog's text exactly, so the row says so.
- 2026-10-10 executor: every run enrols before the lookup, so a run
  that stops at the title joins a device too (six "Unnamed device"
  rows after six runs). The row says so.

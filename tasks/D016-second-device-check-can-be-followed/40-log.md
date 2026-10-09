# Log — D016

- 2026-10-10 preparer: device B needs no sync of its own before opening
  the note. The F112 review read it as missing one, but `Command::Open`
  already runs the bootstrap pull (`application/session.rs` `open`). The
  sync that is missing is the first device's: without it the pull
  brings nothing and `OpenNote` is refused `NoSuchNote`.
- 2026-10-10 preparer: none of D021, D034, D037, `golden_path_check.py`
  or the live tests runs a second device against the app, so nothing in
  the task's scope was already done.

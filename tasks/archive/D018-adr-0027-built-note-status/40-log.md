# Log

- Baseline: `cairn adr check` reported no findings before the edit.
- The open question in the description (does `built: partial` still name
  a missing part) settled on the board: F099, the web client over the
  core, is in the backlog and its description carries the copy-notice
  screen. So `built` stays `partial` and the note names F099, in the
  form ADR-0037's note names F093.
- The pre-commit hook's `roady task check` refused twice for reasons
  outside the change: first D018 itself (status set by hand to
  in-progress while the directory sat in `backlog/`; `roady task
  organize D018` stages the move and does not commit), then T048, which
  another session was preparing in the shared store. Once that session
  had moved T048, the commit went through with the hook passing in full.

# Fix the purged-note test's comment on when commands are refused

# Abstract

A core test about an open note purged on another device explains that a
read or keystroke "queued behind the pass" is refused. Since F151,
commands are no longer queued behind a sync run; what is refused is a
read or edit that arrives after the step that applied the note's
deletion, as the application API page says. A developer reading the
comment learns a boundary the core no longer has; the test itself is
right.

# Context

Found by the lead after `F151` and `U016` landed (2026-09-26). The
test's assertions are right: it syncs, then sends the read and the
keystroke after the pass returned, which is after the step. Only the
comment's reason is stale. Cheap, v2.1.

```yaml
at 0607bb0f:
  core/crates/keepclone-core/tests/application_rows.rs:331-335
    /// What an editor open on the purged note reads, and all it reads:
    /// the pass reports the note moved and drops its session, so a read
    /// or a keystroke queued behind the pass is refused as not open, and
    /// opening it again is refused for good. ...
  :336-385 the test: OpenNote, sync_as(.., 1), then Note and Edit ->
    NoteNotOpen, OpenNote -> NoSuchNote, CloseNote
  core/doc/architecture/application-api.md:1953-1973 (63da9fb5, U016)
    "the step that applied its tombstone drops its session: a read or
     an edit after that step answers NoteNotOpen"; "The page's step is
     where what is kept ends"; "those served while the page was out
     included"
  core/crates/keepclone-core/tests/application_record.rs:544
    a_keystroke_after_the_step_that_purges_its_note_is_kept_nowhere
    pins both sides of the step
at 484bc7cb (re-read 2026-10-07): the comment and the test unchanged;
  the page's paragraphs are application-api.md:2066-2086
```

# Goal

The comment says what the test pins in the page's terms: the pass
reports the note moved, the step that applied the tombstone dropped
its session, and a read or an edit after it is refused as not open.

# Acceptance Criteria

- `application_rows.rs:331-335` names no queue behind the pass; it
  says the refusal follows the step that applied the tombstone, and
  may point at `application_record.rs`'s test for the other side of
  the step.
- No assertion changes.
- `cd core && cargo fmt --check` and `cargo clippy --all-targets -- -D
  warnings` are clean; the one test passes.

# Evidence

- `core/crates/keepclone-core/tests/application_rows.rs:331-385`
- `core/doc/architecture/application-api.md:1953-1973` (U016,
  63da9fb5)
- `core/crates/keepclone-core/tests/application_record.rs:544`
- `F151` (done): the record pass parks, so commands are served while
  it is out

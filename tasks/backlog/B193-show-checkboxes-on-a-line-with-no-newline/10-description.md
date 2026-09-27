# Show the checkboxes of a note whose last line lost its newline

# Abstract

Showing checkboxes fails with `NoSuchLine` on a body whose first
keyless line is its last line and that line has no `\n` — a one-line
note whose `\n` another device deleted while this one typed into it,
or a note whose other lines are all keyed and ranked already. The
register the show set before failing stays in the open transaction
and rides on the next commit, so the note becomes a checklist later,
on an unrelated edit, with that line keyless. `T072`'s batch writes
the `\n` before it mints and so stops the failure incidentally, but
it claims and tests nothing about it (its default 7).

# Context

Found in `T072`'s preparation, 2026-09-27. Read at `5bd312a6`, in
`core/crates/keepclone-document/src/`:

```yaml
editor/checklist.rs:23-50  show_checkboxes: set_meta(ShowCheckboxes,
                           true) first; then per unranked line key_of,
                           place_line; finish only at the end
editor.rs:349-368          key_of -> mint_key -> newline_key(line),
                           then set_line_attribute(Key)
loro/document.rs:
  264-273  writable_body: appends the last line's \n when characters
           stand after the final one; only set_line_attribute calls it
  316-324  newline_position: NoSuchLine when the line has no \n
  535-539  newline_key: self.body(), not writable_body()
loro/body.rs:              read_lines counts the characters after the
                           final \n as a line
```

When an earlier keyless line comes first, its `set_line_attribute`
appends the missing `\n` and the last line's `newline_key` then finds
it; the failure needs the last line to be the first write.

What `?` leaves behind: `set_meta` has already written the register,
and `finish` (the one commit) is never reached. The next command that
commits carries the register with it.

## Open questions

- Whether a failed show (for any reason) must also leave the register
  unset — the check before the first write, or the register written
  last — or whether T072's batch making this path unable to fail is
  enough.

# Goal

Showing checkboxes on a note whose last line lost its `\n` gives that
line its `\n`, a key and a placement, like any other line, and a show
that fails leaves no register behind for a later commit.

# Acceptance Criteria

- A test: a one-line body with no `\n` (the `\n` deleted by a second
  device's delta), `show_checkboxes` succeeds, the line holds a key and
  a placement, and the body ends in `\n`. Red on `5bd312a6`.
- The same with a multi-line body whose other lines are keyed and
  ranked and whose last line has no `\n`.
- The open question answered, and if the register must not outlive a
  failed show, a test that says so.
- `core/doc/architecture/document.md`'s Checkboxes section says a
  last line with no `\n` is given one by the show.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `T072`'s `30-plan.md`, "Open to veto" 7 ("T072 claims and tests
  nothing about it: filed apart"), 2026-09-27
- `core/crates/keepclone-document/src/editor/checklist.rs:23-50`,
  `editor.rs:349-368`, `loro/document.rs:264-273, 316-324, 535-539`
  at `5bd312a6`
- Depends on `T072`: the batch that moves the `\n` write before the
  mint, which this pins

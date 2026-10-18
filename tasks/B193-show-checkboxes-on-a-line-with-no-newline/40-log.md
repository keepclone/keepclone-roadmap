# Log: B193

- 2026-10-18 lead: prepared under a lead; ready, no signal. The double-newline anomaly the preparer noticed is filed as B238, milestone none.
- 2026-10-18 lead: executor starts in agent3 from 08e5928e.

## Execution, 2026-10-18

Branch `fix/B193-checkboxes-when-the-last-newline-is-lost`, cut from
`08e5928e` (main). The lead took over the status steps: no `roady task
start` or `roady task review` was run; the lead gave permission to
commit on the branch and in the store.

Assumptions under "Definition of done", checked against the tree:

- `mint_key` callers: held. `editor.rs` `writable` (empty body),
  `editor/lines.rs` `split`, `editor/text.rs` (the paste),
  `editor/checklist.rs` `append_item`; through `key_of`: `indent`,
  `outdent_line`, `as_one_item`, `drag`, `lines.rs` `adopt`.
- `LoroDocument` and `Recording` are the only `Document` implementors;
  `Recording` does not override `write_line_attributes`: held.
- `tests/support` has `Devices` (`devices_with`, `sync`): held.
- `5bd312a6` is the last tree before T072's batch, `dd978bfe` its tip:
  held (`git log 5bd312a6..dd978bfe` ends in T072's three commits).
- Main moved since the plan, but `core/crates/keepclone-document/src`
  is the same at `488d77c4` and `08e5928e` (`git diff --stat` empty),
  so the outdent and indent claims ran red on the base tree itself
  rather than on a checkout of `488d77c4`.

Veto 6, the show's red: run as the mutation the table allows (the
show's writes made one by one in `show_checkboxes`, as at `5bd312a6`)
rather than a checkout of `5bd312a6`, so the warm target served it.

Dead end on the way to the pin's mutation: a batch of one that wrote
its mark twice left the operations equal to the calls one by one, so
Loro writes no second operation for a mark with the value the
character already holds. That mutation could not show anything; the
one recorded in the result changes the minted key instead.

A test beyond the plan's four: the lead asked for a pin that nothing
changes where the line has its `\n`. It runs every operation that
mints a key (indent, outdent, add item, return, a first character on
an empty checklist) once through `LoroDocument`'s batch and once
through `Recording`, whose batch is the trait's default, the two calls
`mint_key` made before, and compares the operations. It sits in
`tests/checklist.rs` with the others (veto 5), with its own copy
helper: `tests/support` stays untouched.

Committed on the branch with the lead's permission; tip `22171f94`.
Gates green there; the counts and mutations are in `50-result.md`.

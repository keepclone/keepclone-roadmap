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

## Review round 1, 2026-10-18

Reviewer, at tip `22171f94` (base `08e5928e`), in agent3. Exit: **back**,
one finding.

```yaml
gates:  fmt --check, clippy -D warnings, cargo test, cairn arch check:
        all exit 0 at the tip
criteria:
  - show on a one-line note a second device emptied:  shown
    by: test builds it through Devices (phone delete_line(0) on "milk",
        laptop types "y" at 4, sync; asserts "y" with no \n first).
        Mutation "show writes one by one" (loop of newline_key +
        set_line_attribute in show_checkboxes): 99 passed, 2 failed,
        the two show tests, NoSuchLine {line 0} and {line 2}
  - the same below ranked, keyed lines:  shown (same mutation)
  - outdent and indent on such a line:  shown
    by: old mint_key restored: 99 passed, 2 failed, the outdent and
        indent tests, NoSuchLine {line 2, lines 2}. src identical at
        488d77c4 and 08e5928e (git diff --stat empty)
  - nothing changes where the line has its \n:  shown
    by: suite green; the pin, see below
  - document.md says it:  partly, see finding 1
  - gates:  shown
mutations:
  batch mints key ^ 2:          96 passed, 5 failed: the five new tests
  batch marks every write twice: checklist and one-pass suites green;
                                Loro makes no operation for a repeated
                                mark, so nothing is written to see
  own: batch of one writes a stray key (key ^ 2) before the real one,
       same final state:        100 passed, 1 failed: the pin alone
  own: mint_key writes Set(Key 1) before MintKey (both pin sides see
       it):                     pin green; add_item_writes_the_new_lines_
                                key_and_placement and a_return_writes_...
                                red
boundaries: show_checkboxes, loro/document.rs, document.rs, tests/support,
            Session::run untouched (diff --stat: editor.rs, checklist.rs,
            document.md); B238 not in the accepted anomalies; no wire,
            binding, shell or ADR change
```

The pin holds as a test: it compares `LoroDocument`'s batch of one with
the trait's default, which is the two old calls, on each way a key is
minted, and an extra operation that leaves the same state turns it red
alone. A change inside `mint_key` reaches both of its sides; the
existing `Recording` tests catch that.

Findings:

1. Two sentences still say a body cannot lack its final `\n`, which this
   task now handles and documents: `core/crates/keepclone-document/src/
   editor.rs` lines 16-17 ("Every line ends in its own `\n`, so the body
   is empty or ends in `\n`"), contradicted by `mint_key`'s doc in the
   same file (lines 352-354); and `core/doc/architecture/document.md`
   lines 94-95 (bold "Every line ends in its own `\n`, the last one
   included"), contradicted by the same page at lines 772-775 and 911.
   Shown by reading the tip. One clause each naming the merge exception
   and that the next write gives the `\n` back.

Noticed: `50-result.md` reports mutation A as 4 failed (show, outdent,
indent); at the tip it turns only the two show tests red, so that count
was taken without the fix.
- 2026-10-18 lead: review round 1 at 22171f94, exit back, 1 finding (two sentences still say a body always ends in a newline), reviewer ran its own probes. Executor fixes them and rebases onto 7d7281fb for round 2.

### Executor's answer, round 1

- Finding 1: fixed. The body rule in `editor.rs`'s module doc
  ("Positions") and in `document.md` ("Every line ends in its own
  `\n`") each name the merge case, and say that the next body write
  gives the `\n` back.
- Mutation A count: the reviewer is right; my run was on the tree
  without the fix. I ran it again at the new tip: 99 passed, 2
  failed, the two show tests. The result now says so.
- Rebased onto main `7d7281fb`; there was no conflict (B235's change
  to `document.md` merged cleanly). The doc fix is folded into the one
  task commit with `--amend`. New tip `d11d6ae6`. fmt, clippy and
  `cairn arch check` exit 0; `cargo test --no-fail-fast` gives 2039
  passed, 0 failed, 63 ignored.

## Review round 2, 2026-10-18

Reviewer, at tip `d11d6ae6` (on `7d7281fb`), in agent3. Exit: **accept**.

```yaml
finding 1:  closed. editor.rs module doc ("Positions") and document.md's
            body rule each name the merge case and say the next body
            write gives the line its \n. True of the code: insert_text,
            delete_text, set_mark, set_line_attribute and
            write_line_attributes in loro/document.rs all go through
            writable_body
merge:      git diff 7d7281fb d11d6ae6 on document.md shows only this
            task's three passages; B235's text is untouched
checklist:  cargo test -p keepclone-document --test checklist:
            101 passed, 0 failed
mutation:   batch of one writes a stray key before the real one:
            100 passed, 1 failed, the pin alone; reverted, tree clean
result:     mutation A count corrected to 2 in 50-result.md
```
- 2026-10-18 lead: round 2 at d11d6ae6 (rebased onto 7d7281fb by the executor), exit accept, 0 findings; reviewer ran its own probes both rounds. main is 7d7281fb, in the branch.
- 2026-10-18 lead: rebased without conflict onto cd8aa6e1 (B200, mobile only): core suites rerun by the lead in agent3.
- 2026-10-18 lead: tip f40e0adc; cargo fmt, clippy, cargo test --no-fail-fast (2039 passed, 0 failed, 63 ignored) and cairn arch check rerun by the lead in agent3.

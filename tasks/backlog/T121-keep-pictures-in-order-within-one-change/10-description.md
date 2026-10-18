# Keep pictures in the order they were added when several are added in one change

# Abstract

A note reads its pictures back in the order of their tags, and a tag
ends in a counter that is not zero-padded, so inside one change the
tenth add sorts before the second ("….10" before "….2"). No person sees
it today, because every path that adds a picture commits each one on
its own; a developer who adds several pictures in one change (an
import, a batch attach) would get a note whose pictures come back
shuffled, for example 20 pictures read as 8–17, 0, 18, 19, 1–7. It
matters because nothing would fail: the pictures are all there, only
their order is wrong, on every device.

# Context

Found executing `T109` (its `40-log.md` and `50-result.md`, Noticed),
2026-10-18; the mechanism confirmed by T109's reviewer. `T109` does not
fix it: `tags.rs` and the stored tag are outside its Boundaries.

```yaml
the code, at main 78e67c58:
  keepclone-document/src/loro/tags.rs fresh():
    "{:010}.{peer}.{counter}": lamport zero-padded, counter not
  keepclone-document/src/loro/sets.rs members():
    a member's adds sorted by the tag string
  keepclone-document/src/loro/document.rs attachments():
    pictures in the order of each hash's first tag (D2a: the newest
    add of a hash is its largest tag, by the same sort)
  the counter: LoroDocument.token_counter, one per open document,
    shared by labels and pictures, carried across commits
when two tags share a lamport: only adds made in one uncommitted
  change; next_lamport reads the oplog frontiers, which a pending
  add does not move
who adds several in one change today: nobody.
  Session::add_attachment, editor/content.rs and copy.rs commit after
  every add
```

Probes, run in `tests/same_bytes.rs` on T109's branch and removed:

```yaml
one change, a label then 20 pictures:
  read back: sized-8 … sized-17, sized-0, sized-18, sized-19, unsized,
    sized-1 … sized-7
12 pictures each committed, then 12 through Session::add_attachment:
  read back in the order added
```

Known facts: the sort, the padding, the two probes. Assumption: no
shell or core path will batch adds without a commit between them
until someone writes one. Open question: pad the counter in the tag
(changes what is stored; nothing has shipped), or sort a member's tags
by their parsed parts in `members()` (stored tags unchanged). Both
also fix which add D2a calls the newest.

Labels are a set read by id; their order is not shown, so only the
newest-add rule touches them.

# Goal

Pictures added in one change read back in the order they were added,
on every device, however many there are.

# Acceptance Criteria

- Twenty pictures added in one change, without a commit between them,
  read back from `attachments()` in the order they were added; a test
  in the ordinary suite holds it.
- A hash added twice in one change with different dimensions reads
  its later add, past the tenth tag of the change.
- Every existing test passes.

# Evidence

- `core/crates/keepclone-document/src/loro/tags.rs` (`fresh`),
  `loro/sets.rs` (`members`), `loro/document.rs` (`attachments`)
- `T109`'s `50-result.md`, Noticed, and its `40-log.md`, Review round 1
  (`tags.rs: confirmed by reading`)

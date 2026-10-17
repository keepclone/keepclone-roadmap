- 2026-10-18 lead: prepared under a lead; depends_on B045 added so the branch cuts after B045's bindings.md section lands. Ready.

## Execution

Branch `doc/D040-message-comments-need-a-regeneration`, cut from
176a145b (B045's commit) as the lead's brief said, not from `main`.

Assumptions, checked at 176a145b:

- B045's section is in bindings.md: held ("One call is synchronous, and
  only because it is pure" at :461; the plan said after :458).
- The gate sentence names only `api.rs` (:24), and the third-party-Dart
  section (:356-373) is followed by the frb-callback-panic heading
  (:375): held.
- toolbox.md:734 says "Run after any edit to `api.rs`": held.
- Copied and not-copied lists: held. Header says frb 2.13.0. Copied:
  `ChecklistRow` (messages.rs:2059 -> messages.dart:337), `Activity`
  (-> :53), `Command::Start` (-> :404), `Reply::Counted.archived_count`
  (messages.rs:756 -> messages.dart:2209 and messages.freezed.dart:12990).
  Not copied: the `///` above `Command` and `Reply`.
- `cairn arch check` clean before the edit: held ("no findings").

The toolbox clause made line 736 longer than 80 characters; the next
line was reflowed with no word changed.
- 2026-10-18 lead, review round 1: exit back (1 finding: doc/toolbox.md:737 was 88 characters). Rewrapped by the lead in agent1 and amended, tip 8e34bc87 -> 0324aafd (no word changed); hashes in the log and result updated by the lead; reviewer re-checks. Every check could run.
- 2026-10-18 lead, review round 2: exit back (1 finding: the lead's rewrap left toolbox.md:740 at 97 characters). Paragraph reflowed by the lead and amended, tip -> 0324aafd; reviewer re-checks.
- 2026-10-18 lead, review round 3: exit accept (0 findings), tip 0324aafd.

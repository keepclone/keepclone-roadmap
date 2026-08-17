# Version history browsing and a retention policy

# Abstract

Every retained snapshot is a version nobody can see

# Context

Full history is kept and no policy governs it - ADR-0016 defers the
retention rule and names three surfaces it would need.

# Goal

Build the version list for a note over the retained snapshots,
restore-to-version, and the retention policy itself (what is thinned, when,
and who decides), with the metrics from F027 making the cost visible where
the choice is made. Same work provides the source for F013's conflict
copies.

# Acceptance Criteria

- A note's retained snapshots are browsable, and any of them can be
  restored.
- A retention policy states what is thinned, when, and who decides.
- The storage cost is visible where the choice is made.
- ADR-0016's deferred retention rule is settled rather than deferred again.

# Evidence

- ADR-0016:32-46
- doc/architecture.md:320 - retention policy and the storage UI, still open

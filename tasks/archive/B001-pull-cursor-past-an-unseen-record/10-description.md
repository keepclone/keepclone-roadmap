# Stop pull from advancing a cursor past an unseen record

# Abstract

Pull can skip a change forever

# Context

pull runs the row query and the high-water-mark read in one READ COMMITTED
transaction without the advisory lock push takes, so a push committing
between the two statements is excluded from the page but included in the new
cursor. That sequence is never delivered.

# Goal

Read the high-water mark before the row query (or lock as push does) and add
a Testcontainers test that interleaves a push between a pull's two reads.

# Acceptance Criteria

- The cursor a pull returns never exceeds the highest sequence that pull
  actually delivered, including for an empty page.
- A push committing between the pull's two reads is either included in the
  page or left below the returned cursor.
- A Testcontainers test interleaves a push between a pull's two reads and
  fails against the current implementation.
- The mechanism chosen - early high-water-mark read or advisory lock - is
  stated in the code and in backend/doc/architecture.md.

# Evidence

- architecture-and-drift-review.md B1
- SyncService.kt:89-119
- ChangeLogStore.kt:167-173
- ADR-0012

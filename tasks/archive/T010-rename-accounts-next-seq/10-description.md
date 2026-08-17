# Rename accounts.next_seq to last_seq

# Abstract

One column, two meanings

# Context

nextSeq() is update accounts set next_seq = next_seq + 1 returning next_seq
and the returned post-increment value becomes the row's seq, so after the
first push the column reads 1 and sequence 1 exists: it holds the highest
allocated sequence, not the next free one. maxSeq() reads the same column
and documents it correctly, under the opposite name.

# Goal

Rename while there is still a single Flyway migration file, or document the
post-increment convention on the column.

# Acceptance Criteria

- The column is named for what it holds - the highest allocated sequence -
  or the post-increment convention is documented on it.
- V1__init.sql, ChangeLogStore and its KDoc agree.
- A container brought up fresh starts and Flyway is happy.

# Evidence

- architecture-and-drift-review.md C1
- V1__init.sql:19-29
- ChangeLogStore.kt:61-66

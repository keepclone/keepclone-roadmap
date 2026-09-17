# Delete the account and everything it stored

# Abstract

A user deletes their account, and the server removes every row, blob,
device and key it held for it.

# Context

Filed on the maintainer's request on 2026-09-17, briefly, to have it on
the board. It came up in F098: a labels or devices record that loses the
race for the settings pointer stays on the server unread, which the
maintainer accepted because account deletion removes everything.

Nothing is examined yet.

# Goal

Deleting the account leaves nothing of it on the server.

# Acceptance Criteria

To be written in preparation.

# Evidence

- F098's log, the losing labels or devices record

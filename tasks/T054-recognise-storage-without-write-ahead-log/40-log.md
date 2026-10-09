# Log

## Preparation

- The description first put the kind on `CoreStorageErrorKind` only.
  The app never opens the `CoreStorage` handle; only the Dart
  package's own test does. The app's path is `start`, through
  `actor::open`, which throws `CoreUnavailable`. So the kind goes on
  `CoreUnavailableKind` as well.
- What SQLite does when storage cannot hold the log, probed with the
  host's SQLite 3.37 through Python, outside the checkout:
  `PRAGMA journal_mode = WAL` answered `delete` under the `unix-none`
  and `unix-dotfile` VFSes (no shared memory) and for the unnamed
  location. It raised "attempt to write a readonly database" for a
  file in a read-only directory, and "unable to open database file"
  for a new file there. A read-only directory is therefore not a way
  to make this refusal; it is a different failure.

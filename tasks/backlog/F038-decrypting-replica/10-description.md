# Decrypting replica

# Abstract

A sanctioned way to read your own data server-side

# Context

ADR-0005 leaves room for a separate component holding the keys and rendering
readable data, as the sanctioned alternative to weakening the blind server.
It is unbuilt, and only worth building once someone has the need; the local
search index covers the search case for a single user.

# Goal

Build that component: a full-text index on a home server, a backup you can
grep - readable data derived from the blind server's ciphertext by something
that legitimately holds the keys.

# Acceptance Criteria

- A separate component holds the keys and renders readable data.
- The blind server is not weakened to achieve it.

# Evidence

- ADR-0005:47-59

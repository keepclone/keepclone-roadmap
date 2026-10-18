# How the Android upload job reaches a server with a user-installed CA or plain http

# Background

RFC011 d moves picture upload bytes into an Android job the shell owns,
with the core ordering and reading every answer. F155's plan (prepared
2026-10-18) builds that port as messages: `UploadsOrdered` out,
`UploadAnswered` back. The plan's Signal section holds the measurement:
on API 36 a user-installed CA is refused by Android's `HttpURLConnection`
and accepted by the core's client; plain http likewise.

# Discussion

The criterion that decides it: how many trust rules the phone may hold.
If one, h2 (the core's client, over JNI) or h3 (the core's sender for
those people, no background upload for them). If two that must agree,
h1, with the ADR saying so and a test that the declaration follows the
confirmed address.

The lead recommends h1: it keeps d's shape (plain platform code in the
job), and the second rule is a declaration, not code. The cost that
matters is the ADR-0042 revision, which only the maintainer can authorise.

# Reviews

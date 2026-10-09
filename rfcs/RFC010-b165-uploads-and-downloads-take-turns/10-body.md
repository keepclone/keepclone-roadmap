# May a transfer pass take turns between uploads and downloads?

# Background

ADR-0014 section 8: pictures are "downloaded ... behind anything being
uploaded and anything a drawing is waiting on". A transfer pass has a
budget of about 30 seconds and runs uploads until the budget is spent;
a 1 MiB photo on a 100 kbit/s uplink takes about 84 seconds, inside its
bound, so each pass sends one photo and spends its budget. Twenty such
photos hold every download for about 28 minutes (B165's plan, "Held
for the maintainer"; arithmetic from the bounds, not measured). An
upload that fails on every pass holds downloads back for good.

Google Keep shows another device's picture as soon as it can fetch it,
whatever the phone still has to send.

B165 was prepared on 2026-10-09 for either answer. Option d keeps
ADR-0014 as it is and fixes only the failing-upload half. Options a, b
and c revise section 8; a's revision entry is drafted in B165's
30-plan.md under "Held for the maintainer".

# Discussion

What decides it: whether "recent work first" (ADR-0014's r13) means
this device's new picture goes up before anything else in every pass,
which a keeps, or means uploads always finish before any download,
which only d keeps.

Under a the only copy of a new picture is still the first call of every
pass, so nothing a person added waits longer than one download. Under
d a person with a slow uplink and a few photos sees the other device's
picture as a grey box until every upload has gone up, and after F153
the sync screen says a picture is not uploaded when it is.

# Reviews

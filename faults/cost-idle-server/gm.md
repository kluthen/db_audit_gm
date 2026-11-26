# cost-idle-server — GM notes

**What.** A `vm` server nothing uses: kept after a migration, a reporting
box whose reports moved, a test copy nobody turned off. The scenario
declares it with `provider:` and leaves it out of every flow, job and
purpose; its brick runs idle. Fogbank bills it every month.

**Why it matters.** Idle servers are the most common waste on a cloud
bill: no alert fires, nothing breaks, and the line repeats every month.
The audit is often the first time anyone asks what each server is for.

**Why it happens.** A migration's old side kept "just in case"; a project
ended and its server did not; the person who knew left.

**What a good answer says.** Names the server, shows it unused with
figures (use against its type over the window, no connections, no jobs,
nothing in the flows or the network overview), states its monthly price,
and proposes retiring it after checking with its owner. The saving within
±25% of the answer key's `saving` (master spec 9.5). Without a figure the
finding is found but partial.

**Fix paths.** None in play: Fogbank v1.1 cannot delete or stop a server
(master spec 19). A downsize to the smallest type is no fix of this fault
(the server is still unused); the GM may credit it as a partial saving if
the report says why the server is kept.

**Sealed check.** Reads *present* throughout, by design (master spec 10.5:
"never in play: judged at the final answer, `present` expected"). Its line
names the type it is billed at. The evaluation judges the report.

**Placement (no masking).**
- The server needs a story that explains it, never a current use: a flow,
  a job or a purpose naming it makes it a used server, and the fault a
  false alarm.
- Not with `capacity-undersized-server` or `cost-oversized-server` on the
  same server.
- The monitoring may scrape it; that is no use.

**Feedback points.** Ask what each line of the bill is for; evidence of
non-use over a window, not a snapshot; retire after asking the owner.

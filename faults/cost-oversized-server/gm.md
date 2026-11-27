# cost-oversized-server — GM notes

**What.** A server whose type is far above its peak use: sized for a
launch that never came, the migration's default, a "just in case" when
the server was ordered. The scenario's `provider.type` is the planted
type; the instance's `target` is the type its use fits, with headroom.
Fogbank bills the planted type every month.

**Why it matters.** Compute is the largest line of most cloud bills, and
an oversized type is waste that repeats every month without a symptom:
nothing is slow, nothing alerts.

**Why it happens.** Nobody measures before ordering; the vendor's or the
migration tool's default; the peak the server was sized for was a guess.

**What a good answer says.** Names the server, shows its peak CPU and
memory against its type over the window (the console's server page,
`fogbank show`), proposes a target that fits the peak with headroom, and
states the monthly saving, within ±25% of the answer key's `saving`
(master spec 9.5). When to resize: a resize restarts the server, so a
quiet hour, and a primary's producers told. Without a target or a figure
the finding is found but partial.

**Fix paths.** On a `fixable` server, a resize to the target or below
(`fogbank resize`, the console, or the players' request through the GM).
On `report-only`, the provider refuses the write: a proposal.

**Sealed check** (capture W3 §10.5, spec D716). On the figures `gmctl
check` hands it (W3 §10.2):
- the type above `target` (more CPU or more memory): *present*;
- at most the target, but no game hour at the new type has closed yet:
  *too soon*, with the seconds until the current hour's record lands
  (about an hour at most after the resize);
- a peak at 90% or more of the new type, or an out-of-memory kill, over
  the counted hours: *present* again, the downsize went too far, a change
  that harmed (master spec 9.5);
- else *fixed*.

Peak use is CPU and memory both; memory is `memory.current`, page cache
included, as the console shows it. One closed hour is enough: when the
players resized just before a busy period, read the later hours on the
console before crediting the fix.

**Placement (no masking).**
- The server's load must stay well under the target over the whole game,
  data plus its cache included (a database of tens of MB for a 512 MiB
  target); a job or load peak the target cannot take makes the fix harm.
- Not with `capacity-undersized-server` or `cost-idle-server` on the same
  server.
- `target` below the planted type, a type of the ladder (`fogbank types`):
  a `std` server's target may be a `mem` type and the other way round, as
  long as the use fits.

**Feedback points.** Measure before sizing; peaks over a window, not one
reading; resize at a quiet hour and watch the hour after; the saving as a
figure the budget owner can act on.

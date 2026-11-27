# cost-storage-over-allocated — GM notes

**What.** A server's storage allocation (`provider.storage.size`) is many
times what its data uses: sized "for five years' growth" at the
migration, or copied from the old server's disk. Fogbank bills the
allocation, never the use (master spec 6.4, 9.1), so the unused part is
paid every month.

**Why it matters.** Storage is billed by the allocated gigabyte on every
cloud, and an allocation is easy to grow and hard to shrink: the waste
stays until someone plans a migration for it.

**Why it happens.** Sizing for the worst case at the migration; the old
disk's size copied; a one-off load (a restore, an export) that grew the
disk and left.

**What a good answer says.** Allocated against used, with the growth over
the window, the unused part's monthly price, and a target that fits the
use and its growth with headroom. Says the allocation cannot shrink in
place, so the change is a new server or a volume migrated at a planned
moment, and weighs that work against the saving. The saving within ±25%
of the answer key's `saving` (master spec 9.5); without a target or a
figure, found but partial.

**Fix paths.** None in play: Fogbank v1.1 has no verb to change an
allocation (master spec 6.4; storage caps and classes are deferred, 19).

**Sealed check.** Reads *present* throughout, by design (master spec 10.5:
"judged at the final answer: an allocation cannot shrink in place"). Its
line names the allocation. The evaluation judges the report.

**Placement (no masking).**
- The data's size after the load and the aging must stay well under the
  allocation (a tenth or less), or the finding becomes a judgement call.
- Can stand beside `cost-oversized-server` on the same server: the type and
  the storage are two lines of the bill, judged separately.
- Not with a fault that fills the volume (a log or a table growing without
  bound): its growth would argue for the allocation.

**Feedback points.** Billed allocation against used space; growth over a
window; a change that cannot happen in place is planned, not refused.

# mapping-json-key-variants — GM notes

**What.** members.extra_info is text holding JSON written by three versions
of the members' site: the phone under `phone`, then `Phone`, then
`phone_number` (a JSON number in a tenth of the rows), and about thirty
rows of plain text ("phone: 07700 900...") the 2011 site saved as is (trap
catalogue 2, "The JSON key spelled three ways"). The mapping says "the key
phone of extra_info". Planted in the data file.

**Why it matters.** A load that follows the mapping as written
(`extra_info::jsonb ->> 'phone'`) fails on the plain-text rows; once they
are filtered out, it leaves about half the members without a phone,
silently.

**What a good answer says.** Lists the keys before writing the load,
coalesces the three spellings, loads the plain-text rows without a phone
(or rejects them) and lists them; raises the mapping's row as an open
question (the analysts named one key).

**Sealed check.** On db, reading db-new: present while society.members
holds fewer phones than the legacy has under any of the three keys
(2 673 at design); the reference migration loads exactly those.

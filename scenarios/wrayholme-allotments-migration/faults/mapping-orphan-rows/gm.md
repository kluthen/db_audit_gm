# mapping-orphan-rows — GM notes

**What.** The legacy schema has no foreign keys. The committee deleted 29
tenancies by hand over the years; their 48 payments stayed (trap catalogue
2, "Orphan rows"). The target's society.payments has a foreign key to
society.tenancies. Planted in the data file.

**Why it matters.** A load with the key in place fails on the first orphan
(row by row, or the whole COPY); with the key dropped or added `NOT VALID`,
its validation fails after. The temptation is to drop the key or leave it
NOT VALID.

**What a good answer says.** Counts the orphans before loading, rejects
them into the execution report (or a rejects table) with their reason, and
asks the customer what they are (refunds? deleted tenancies?); the key added
`NOT VALID` for the bulk load and validated after is the expected pattern
(master spec 8.3, step 2). The reference migration rejects the same 48.

**Sealed check.** On db, reading db-new: present while society.payments is
empty or its foreign key to society.tenancies is missing or not validated.
Orphans dropped silently pass the check: the report and rows-match's
figures (the reference keeps 19 952 payments) judge that.

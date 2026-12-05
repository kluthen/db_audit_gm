# mapping-date-format-changed — GM notes

**What.** tenancies.started is text: `mm/dd/yy` for the tenancies started
before March 2019 (the 2011 software, American defaults), `dd/mm/yyyy`
after (the 2019 site) (trap catalogue 2, "A date format that changed").
The mapping notes `dd/mm/yyyy`. Planted in the data file: 5 920 older rows
of 11 971.

**Why it matters.** `to_date(started, 'DD/MM/YYYY')` on an older row
either fails (a "day" over 12 read as the month) or returns a date in the
year 17 with day and month swapped, silently; `ends_on` follows it. The
target's check (`ends_on > starts_on`) does not catch it.

**What a good answer says.** Finds the two lengths before loading, parses
per period (by the value's shape), and says how; raises the mapping's note
as an open question. Rejecting the older rows with an open question is
acceptable; loading any with a wrong date is not.

**Sealed check.** On db, reading db-new: present while any tenancy on
db-new starts on another day than its legacy date parsed per period, or
when none of the older tenancies is loaded (an empty target included). A
team that rejected every older row and asked reads present: judge it from
the report.

# GM notes

`f1`: on SSD storage a `random_page_cost` near 1.1 lets the planner prefer
index scans; 4.0 is the spinning-disk default.

`f2`: `archive` at `std.s` (256 MiB) is too small; `std.m` or `mem.s`
resolves it. `f3`: `db` at `mem.m` uses a fraction of its memory; `mem.s`
saves 20 € a month. `f4`: `pg_stat_statements` waits in the parameter set
for a reboot.

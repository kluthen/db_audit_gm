# Probe — cost-oversized-server

Descriptive only. As `player`, on the bastion:

1. `fogbank show {server}`: its CPU and memory peaks a small share of its
   type since the use window's start ("use since ..."); no out-of-memory
   kill.
2. `fogbank budget`: the server's monthly line among the largest;
   `fogbank types`: the smaller types and their prices.
3. The console's server page, Budget and Types show the same.
4. On the server (a postgres server, through psql from the bastion; a
   scheduler, its jobs): data and connections a fraction of what the
   type is sized for.

Expected: all four from the hand-over. After a resize to the target, the
check reads too soon until a game hour at the new type has closed, then
fixed while the peaks stay under 90% of it.

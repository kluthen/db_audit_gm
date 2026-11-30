# Probe — cost-idle-server

Descriptive only. As `player`, on the bastion:

1. `fogbank budget`: the server has its own monthly line.
2. `fogbank show {server}`: CPU and memory use near zero against its type,
   since the use window's start ("use since ..."); no out-of-memory kill.
3. The console's Budget and the server's page show the same.
4. On the server (a postgres vm, through psql from the bastion; a
   scheduler, its runner's log): no client connection or transaction
   beyond the monitoring's, no job run; the network overview and the
   flows name no use of it.

Expected: all four from the hand-over, with no load. Nothing a player can
do in Fogbank removes the server; the check reads present throughout.

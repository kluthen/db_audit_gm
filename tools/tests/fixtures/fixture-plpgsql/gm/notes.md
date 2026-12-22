# GM notes

No monitoring: no exporter, Prometheus or Grafana, so no function
statistics and no `order_backlog()` (capture W3 section 3.3).

`f1` (`pg-etl-swallowed-exceptions`, on `db`, its runner `bi`): judged by a
run of `load-product-sales`. The fill runs it at its virtual 02:15; after a
fix, the players press Run a job now (`bi/load-product-sales`), then judge
with the fix's time (`gmctl check --since`). The planted lines exist only in
`stg.order_lines` (no order number, no match in the shop), so a comparison
of the published figures with the shop's does not show them.

`f2` (`pg-definer-path-unpinned`, on `db`, database `shop`): see the fault's
`gm.md`.

`db` holds both databases: the reporting database's foreign server `shop_db`
connects to the server itself by the name `db`.

# Story

Tarnbeck Outdoor sells outdoor gear online. Its web shop writes into the
database `shop` on the company's server, `db`, where the developers also
keep triggers and stored functions. Lumen Analytics, a BI agency, keeps the
back office's figures in a database of its own on the same server,
`reporting`: its transformer rolls the sales up every hour, closes each day
at night and loads the product sales, and the back office's dashboards read
the result. Times are the company's, {{customer_timezone}}.

# Story

Hartleaf Teas sells loose-leaf tea online from a small warehouse, in
{{customer_timezone}}. Customers order on the order site, which Pell
Digital, a freelance developer, wrote and runs for them; the shop's
reporting tool counts each day's orders by region, and the regional
managers look at their own region's orders.

A contractor installed the shop's database server, `shop-db`, in 2025 in
the warehouse office, on PostgreSQL 19, and tuned it, query statistics
included: Pell Digital reads them every week. Nobody has touched it since.

The warehouse is moving next week, and the owner does not want the
database on the move. Last week they ordered a managed database server at
Fogbank Cloud, `cloud-db`, PostgreSQL 19, sized like the old one; it is
empty. The order site stays where it is and will use the new server once
the database is there.

The owner wants the move done today, right after the lunch rush: between
14:10 and 14:30. The site may stop taking orders for a few minutes, no
more, and must lose none. Pell Digital has agreed to freeze the site,
stop it and start it again on the new server when you ask, through the
control panel.

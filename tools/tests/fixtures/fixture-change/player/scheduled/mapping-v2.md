# Mapping v2

## orders → sales.orders

| Old field | Old type | New field | New type | Notes |
|---|---|---|---|---|
| id | integer | order_id | bigint |  |
| placed | text | placed_at | timestamptz | dd/mm/yyyy hh:mi, customer time |
| total | numeric | total_cents | bigint | times 100 |

<!-- mapping v2 sha256:09f941683da7d25695a661ebc3b0cb7fe023d5e564d307d41506a2d19725531a -->

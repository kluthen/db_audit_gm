# Mapping v1

## orders → sales.orders

| Old field | Old type | New field | New type | Notes |
|---|---|---|---|---|
| id | integer | order_id | bigint |  |
| placed | text | placed_at | timestamptz | dd/mm/yyyy hh:mi, customer time |

<!-- mapping v1 sha256:983961eafa3660b5b8b82a4b2c3081948c692121c71056691a82fedc42cd8d4c -->

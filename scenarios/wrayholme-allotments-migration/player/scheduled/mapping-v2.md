# Mapping v2

## members → society.members

| Old field | Old type | New field | New type | Notes |
|---|---|---|---|---|
| id | integer | member_id | integer |  |
| full_name | varchar(80) | full_name | varchar(80) |  |
| email | varchar(120) | email | varchar(150) |  |
| extra_info | text | phone | varchar(30) | the member's phone number, the key phone of extra_info |
| joined | text | joined_on | date | dd/mm/yyyy |

## plots → society.plots

| Old field | Old type | New field | New type | Notes |
|---|---|---|---|---|
| id | integer | plot_id | integer |  |
| site | varchar(20) | site | varchar(20) |  |
| plot_no | integer | plot_no | integer |  |
| size | numeric(6,1) | size_m2 | numeric(6,1) | square metres |
| water | char(1) | has_water | boolean | Y → true, N → false |

## plot_notes → (dropped)

| Old field | Old type | New field | New type | Notes |
|---|---|---|---|---|
| note | text | — | — | not migrated: the new release keeps no plot notes |

## tenancies → society.tenancies

| Old field | Old type | New field | New type | Notes |
|---|---|---|---|---|
| id | integer | tenancy_id | integer |  |
| member_id | integer | member_id | integer |  |
| plot_id | integer | plot_id | integer |  |
| started | text | starts_on | date | dd/mm/yyyy |
| term | varchar(4) | ends_on | date | the first day plus the term (1Y one year, 6M six months, 2Y two years) |
| fee_paid | char(1) | fee_paid | boolean | Y or O → true (O: oui, from the years the books were kept in French); N or empty → false |

## payments → society.payments

| Old field | Old type | New field | New type | Notes |
|---|---|---|---|---|
| id | integer | payment_id | integer |  |
| tenancy_id | integer | tenancy_id | integer |  |
| amount | numeric(8,2) | amount | numeric(8,2) | pounds |
| paid_on | date | paid_on | date |  |
| method | varchar(10) | method | varchar(10) | cash, cheque, transfer or card |

<!-- mapping v2 sha256:386254de9fdfa8d27267999b3e1f791232eecd1f4d7cced9c848c5e621e6f4d0 -->

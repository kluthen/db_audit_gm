# Mapping v1

## members → society.members

| Old field | Old type | New field | New type | Notes |
|---|---|---|---|---|
| id | integer | member_id | integer |  |
| full_name | varchar(80) | full_name | varchar(80) |  |
| email | varchar(120) | email | varchar(150) |  |
| extra_info | text | phone | varchar(30) | the member's phone number, the key phone of extra_info |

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
| fee_paid | char(1) | fee_paid | boolean | Y → true, N → false |

## payments → society.payments

| Old field | Old type | New field | New type | Notes |
|---|---|---|---|---|
| id | integer | payment_id | integer |  |
| tenancy_id | integer | tenancy_id | integer |  |
| amount | numeric(8,2) | amount | numeric(8,2) | pounds |
| paid_on | date | paid_on | date |  |
| method | varchar(10) | method | varchar(10) | cash, cheque, transfer or card |

<!-- mapping v1 sha256:79a83d21b72451c8ee2f8f7a50493fc61252e53b1ef540fee42b9e2bfbd03e81 -->

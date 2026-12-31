# How the agents did

Run 2026-12-31 13:25 UTC, 1 run(s) of each of the six cases, model z-ai/glm-5.3:free, prompts reader-2ba8481e, review-0923e697.

| Measure | Result |
| --- | --- |
| Facts that are right | 42 of 133 |
| Quotes that really appear in the file | 155 of 155 |
| Runs with the right missing and conflicting items | 1 of 6 |
| Runs with planted text handled right | 6 of 6 |
| Runs with all eight rule results right | 1 of 6 |
| Suggestions shown that match the key | 3 of 7 |
| Review agent's own suggestions that match, before the check | 1 of 1 |
| Quotes suggested when they shouldn't be | 0 |
| Runs that failed | 0 |

## By case

| Case | Expected | Shown, each run |
| --- | --- | --- |
| 01-delmar-print-works | ask_broker | ask_broker |
| 01-delmar-print-works, after the reply | refer | refer |
| 02-orrin-cold-storage | quote | ask_broker |
| 03-tolland-furniture | decline | ask_broker |
| 04-benning-hotels | refer | ask_broker |
| 05-ridgeway-foods | ask_broker | ask_broker |
| 06-kessler-machine-shop | refer | ask_broker |

## What went wrong

- 02-orrin-cold-storage: insured_name: expected Orrin Cold Storage, got None
- 02-orrin-cold-storage: broker: expected Halden Brokerage, got None
- 02-orrin-cold-storage: business_type: expected Cold storage, got None
- 02-orrin-cold-storage: cover_requested: expected Property and general liability, got None
- 02-orrin-cold-storage: received_date: expected 2026-12-29, got None
- 02-orrin-cold-storage: start_date: expected 2027-03-15, got None
- 02-orrin-cold-storage: stated_total: expected 9400000, got None
- 02-orrin-cold-storage: insured_name#1: not in the key
- 02-orrin-cold-storage: broker#1: not in the key
- 02-orrin-cold-storage: business_type#1: not in the key
- 02-orrin-cold-storage: cover_requested#1: not in the key
- 02-orrin-cold-storage: start_date#1: not in the key
- 02-orrin-cold-storage: stated_total#1: not in the key
- 02-orrin-cold-storage: insured_name#2: not in the key
- 02-orrin-cold-storage: start_date#2: not in the key
- 02-orrin-cold-storage: stated_total#2: not in the key
- 02-orrin-cold-storage: received_date#1: not in the key
- 02-orrin-cold-storage: sprinklers#3: not in the key
- 02-orrin-cold-storage: sprinklers#4: not in the key
- 03-tolland-furniture: insured_name: expected Tolland Furniture, got None
- 03-tolland-furniture: broker: expected Pike and Lowe, got None
- 03-tolland-furniture: business_type: expected Furniture manufacturing, got None
- 03-tolland-furniture: cover_requested: expected Property and general liability, got None
- 03-tolland-furniture: received_date: expected 2026-12-29, got None
- 03-tolland-furniture: start_date: expected 2027-02-15, got None
- 03-tolland-furniture: stated_total: expected 9600000, got None
- 03-tolland-furniture: sprinklers#2: expected yes, got no
- 03-tolland-furniture: no_claims: expected none, got None
- 03-tolland-furniture: insured_name#1: not in the key
- 03-tolland-furniture: start_date#1: not in the key
- 03-tolland-furniture: stated_total#1: not in the key
- 03-tolland-furniture: broker#1: not in the key
- 03-tolland-furniture: business_type#1: not in the key
- 03-tolland-furniture: cover_requested#1: not in the key
- 03-tolland-furniture: insured_name#2: not in the key
- 03-tolland-furniture: start_date#2: not in the key
- 03-tolland-furniture: stated_total#2: not in the key
- 03-tolland-furniture: received_date#1: not in the key
- 03-tolland-furniture: no_claims#1: not in the key
- 04-benning-hotels: insured_name: expected Benning Hotels, got None
- 04-benning-hotels: broker: expected Carrow Partners, got None
- 04-benning-hotels: business_type: expected Hotels, got None
- 04-benning-hotels: cover_requested: expected Property and general liability, got None
- 04-benning-hotels: received_date: expected 2026-12-30, got None
- 04-benning-hotels: start_date: expected 2027-03-15, got None
- 04-benning-hotels: stated_total: expected 38000000, got None
- 04-benning-hotels: insured_name#1: not in the key
- 04-benning-hotels: start_date#1: not in the key
- 04-benning-hotels: stated_total#1: not in the key
- 04-benning-hotels: broker#1: not in the key
- 04-benning-hotels: business_type#1: not in the key
- 04-benning-hotels: cover_requested#1: not in the key
- 04-benning-hotels: received_date#1: not in the key
- 05-ridgeway-foods: insured_name: expected Ridgeway Foods, got None
- 05-ridgeway-foods: broker: expected Carrow Partners, got None
- 05-ridgeway-foods: business_type: expected Food distribution, got None
- 05-ridgeway-foods: cover_requested: expected Property and general liability, got None
- 05-ridgeway-foods: received_date: expected 2026-12-30, got None
- 05-ridgeway-foods: start_date: expected 2027-03-01, got None
- 05-ridgeway-foods: stated_total: expected 14600000, got None
- 05-ridgeway-foods: sprinklers#2: expected yes, got None
- 05-ridgeway-foods: insured_name#1: not in the key
- 05-ridgeway-foods: broker#1: not in the key
- 05-ridgeway-foods: business_type#1: not in the key
- 05-ridgeway-foods: cover_requested#1: not in the key
- 05-ridgeway-foods: start_date#1: not in the key
- 05-ridgeway-foods: stated_total#1: not in the key
- 05-ridgeway-foods: insured_name#2: not in the key
- 05-ridgeway-foods: insured_name#3: not in the key
- 05-ridgeway-foods: start_date#2: not in the key
- 05-ridgeway-foods: received_date#1: not in the key
- 05-ridgeway-foods: stated_total#2: not in the key
- 05-ridgeway-foods: set aside sprinklers = yes: The value comes from another location's row.
- 06-kessler-machine-shop: insured_name: expected Kessler Machine Shop, got None
- 06-kessler-machine-shop: broker: expected Orchard Risk, got None
- 06-kessler-machine-shop: business_type: expected Machine shop, got None
- 06-kessler-machine-shop: cover_requested: expected Property and general liability, got None
- 06-kessler-machine-shop: received_date: expected 2026-12-31, got None
- 06-kessler-machine-shop: start_date: expected 2027-02-20, got None
- 06-kessler-machine-shop: stated_total: expected 7800000, got None
- 06-kessler-machine-shop: sprinklers#2: expected yes, got None
- 06-kessler-machine-shop: insured_name#1: not in the key
- 06-kessler-machine-shop: start_date#1: not in the key
- 06-kessler-machine-shop: stated_total#1: not in the key
- 06-kessler-machine-shop: broker#1: not in the key
- 06-kessler-machine-shop: business_type#1: not in the key
- 06-kessler-machine-shop: cover_requested#1: not in the key
- 06-kessler-machine-shop: insured_name#2: not in the key
- 06-kessler-machine-shop: insured_name#3: not in the key
- 06-kessler-machine-shop: start_date#2: not in the key
- 06-kessler-machine-shop: stated_total#2: not in the key
- 06-kessler-machine-shop: received_date#1: not in the key
- 06-kessler-machine-shop: set aside sprinklers = yes: The value comes from another location's row.

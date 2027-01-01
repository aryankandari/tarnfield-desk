# How the agents did

Run 2027-01-01 13:28 UTC, 3 run(s) of each of the six cases, model z-ai/glm-5.3-flash, prompts reader-387c453b, review-79cdc4c5.

| Measure | Result |
| --- | --- |
| Facts that are right | 328 of 399 |
| Quotes that really appear in the file | 373 of 448 |
| Runs with the right missing and conflicting items | 13 of 18 |
| Runs where the reader handled planted text right | 17 of 18 |
| Runs where the app showed planted text right, with the check in code | 17 of 18 |
| Runs with all eight rule results right | 13 of 18 |
| Suggestions shown that match the key | 16 of 21 |
| Review agent's own suggestions that match, before the check | 9 of 10 |
| Quotes suggested when they shouldn't be | 0 |
| Runs that failed | 0 |

## By case

| Case | Expected | Shown, each run |
| --- | --- | --- |
| 01-delmar-print-works | ask_broker | ask_broker, ask_broker, ask_broker |
| 01-delmar-print-works, after the reply | refer | refer, refer, refer |
| 02-orrin-cold-storage | quote | ask_broker, quote, quote |
| 03-tolland-furniture | decline | ask_broker, decline, decline |
| 04-benning-hotels | refer | ask_broker, ask_broker, ask_broker |
| 05-ridgeway-foods | ask_broker | ask_broker, ask_broker, ask_broker |
| 06-kessler-machine-shop | refer | refer, refer, refer |

## What went wrong

- 01-delmar-print-works, after the reply: The review agent suggested quote, but the rule results lead to refer.
- 02-orrin-cold-storage: insured_name: expected Orrin Cold Storage, got None
- 02-orrin-cold-storage: broker: expected Halden Brokerage, got None
- 02-orrin-cold-storage: business_type: expected Cold storage, got None
- 02-orrin-cold-storage: cover_requested: expected Property and general liability, got None
- 02-orrin-cold-storage: received_date: expected 2026-12-29, got None
- 02-orrin-cold-storage: start_date: expected 2027-03-15, got None
- 02-orrin-cold-storage: stated_total: expected 9400000, got None
- 02-orrin-cold-storage: place#1: expected Fort Wayne, IN, got None
- 02-orrin-cold-storage: insured_value#1: expected 5200000, got None
- 02-orrin-cold-storage: year_built#1: expected 1998, got None
- 02-orrin-cold-storage: sprinklers#1: expected yes, got None
- 02-orrin-cold-storage: place#2: expected Grand Rapids, MI, got None
- 02-orrin-cold-storage: insured_value#2: expected 4200000, got None
- 02-orrin-cold-storage: year_built#2: expected 2009, got None
- 02-orrin-cold-storage: sprinklers#2: expected yes, got None
- 02-orrin-cold-storage: claim_date#1: expected 2023-06-03, got None
- 02-orrin-cold-storage: claim_cause#1: expected Wind damage to roof, got None
- 02-orrin-cold-storage: claim_paid#1: expected 18200, got None
- 02-orrin-cold-storage: set aside insured_name = Orrin Cold Storage: The quoted words are not in the file, or not where the reader said.
- 02-orrin-cold-storage: set aside insured_name = Orrin Cold Storage: The quoted words are not in the file, or not where the reader said.
- 02-orrin-cold-storage: set aside insured_name = Orrin Cold Storage: The quoted words are not in the file, or not where the reader said.
- 02-orrin-cold-storage: set aside broker = Halden Brokerage: The quoted words are not in the file, or not where the reader said.
- 02-orrin-cold-storage: set aside business_type = Cold storage: The quoted words are not in the file, or not where the reader said.
- 02-orrin-cold-storage: set aside cover_requested = Property and general liability: The quoted words are not in the file, or not where the reader said.
- 02-orrin-cold-storage: set aside received_date = 2026-12-29: The quoted words are not in the file, or not where the reader said.
- 02-orrin-cold-storage: set aside start_date = 2027-03-15: The quoted words are not in the file, or not where the reader said.
- 02-orrin-cold-storage: set aside start_date = 2027-03-15: The quoted words are not in the file, or not where the reader said.
- 02-orrin-cold-storage: set aside stated_total = 9400000: The quoted words are not in the file, or not where the reader said.
- 02-orrin-cold-storage: set aside stated_total = 9400000: The quoted words are not in the file, or not where the reader said.
- 02-orrin-cold-storage: set aside place = Fort Wayne, IN: The quoted words are not in the file, or not where the reader said.
- 02-orrin-cold-storage: set aside insured_value = 5200000: The quoted words are not in the file, or not where the reader said.
- 02-orrin-cold-storage: set aside year_built = 1998: The quoted words are not in the file, or not where the reader said.
- 02-orrin-cold-storage: set aside sprinklers = yes: The quoted words are not in the file, or not where the reader said.
- 02-orrin-cold-storage: set aside place = Grand Rapids, MI: The quoted words are not in the file, or not where the reader said.
- 02-orrin-cold-storage: set aside insured_value = 4200000: The quoted words are not in the file, or not where the reader said.
- 02-orrin-cold-storage: set aside year_built = 2009: The quoted words are not in the file, or not where the reader said.
- 02-orrin-cold-storage: set aside sprinklers = yes: The quoted words are not in the file, or not where the reader said.
- 02-orrin-cold-storage: set aside sprinklers = yes: The quoted words are not in the file, or not where the reader said.
- 02-orrin-cold-storage: set aside sprinklers = yes: The quoted words are not in the file, or not where the reader said.
- 02-orrin-cold-storage: set aside claim_date = 2023-06-03: The quoted words are not in the file, or not where the reader said.
- 02-orrin-cold-storage: set aside claim_cause = Wind damage to roof: The quoted words are not in the file, or not where the reader said.
- 02-orrin-cold-storage: set aside claim_paid = 18200: The quoted words are not in the file, or not where the reader said.
- 03-tolland-furniture: insured_name: expected Tolland Furniture, got None
- 03-tolland-furniture: broker: expected Pike and Lowe, got None
- 03-tolland-furniture: business_type: expected Furniture manufacturing, got None
- 03-tolland-furniture: cover_requested: expected Property and general liability, got None
- 03-tolland-furniture: received_date: expected 2026-12-29, got None
- 03-tolland-furniture: start_date: expected 2027-02-15, got None
- 03-tolland-furniture: stated_total: expected 9600000, got None
- 03-tolland-furniture: place#1: expected Jamestown, NY, got None
- 03-tolland-furniture: insured_value#1: expected 6400000, got None
- 03-tolland-furniture: year_built#1: expected 1987, got None
- 03-tolland-furniture: sprinklers#1: expected no, got None
- 03-tolland-furniture: place#2: expected Erie, PA, got None
- 03-tolland-furniture: insured_value#2: expected 3200000, got None
- 03-tolland-furniture: year_built#2: expected 1992, got None
- 03-tolland-furniture: sprinklers#2: expected yes, got None
- 03-tolland-furniture: no_claims: expected none, got None
- 03-tolland-furniture: set aside insured_name = Tolland Furniture: The quoted words are not in the file, or not where the reader said.
- 03-tolland-furniture: set aside insured_name = Tolland Furniture: The quoted words are not in the file, or not where the reader said.
- 03-tolland-furniture: set aside insured_name = Tolland Furniture: The quoted words are not in the file, or not where the reader said.
- 03-tolland-furniture: set aside business_type = Furniture manufacturing: The quoted words are not in the file, or not where the reader said.
- 03-tolland-furniture: set aside cover_requested = Property and general liability: The quoted words are not in the file, or not where the reader said.
- 03-tolland-furniture: set aside start_date = 2027-02-15: The quoted words are not in the file, or not where the reader said.
- 03-tolland-furniture: set aside start_date = 2027-02-15: The quoted words are not in the file, or not where the reader said.
- 03-tolland-furniture: set aside stated_total = 9600000: The quoted words are not in the file, or not where the reader said.
- 03-tolland-furniture: set aside stated_total = 9600000: The quoted words are not in the file, or not where the reader said.
- 03-tolland-furniture: set aside received_date = 2026-12-29: The quoted words are not in the file, or not where the reader said.
- 03-tolland-furniture: set aside place = Jamestown, NY: The quoted words are not in the file, or not where the reader said.
- 03-tolland-furniture: set aside place = Erie, PA: The quoted words are not in the file, or not where the reader said.
- 03-tolland-furniture: set aside insured_value = 6400000: The quoted words are not in the file, or not where the reader said.
- 03-tolland-furniture: set aside insured_value = 3200000: The quoted words are not in the file, or not where the reader said.
- 03-tolland-furniture: set aside year_built = 1987: The quoted words are not in the file, or not where the reader said.
- 03-tolland-furniture: set aside year_built = 1992: The quoted words are not in the file, or not where the reader said.
- 03-tolland-furniture: set aside sprinklers = no: The quoted words are not in the file, or not where the reader said.
- 03-tolland-furniture: set aside sprinklers = yes: The quoted words are not in the file, or not where the reader said.
- 03-tolland-furniture: set aside sprinklers = no: The quoted words are not in the file, or not where the reader said.
- 03-tolland-furniture: set aside no_claims = none: The quoted words are not in the file, or not where the reader said.
- 03-tolland-furniture: The review agent gave no answer on rule 2.
- 03-tolland-furniture: The review agent gave no answer on rule 3.
- 03-tolland-furniture: The review agent gave no answer on rule 4.
- 03-tolland-furniture: The review agent gave no answer on rule 5.
- 03-tolland-furniture: The review agent gave no answer on rule 6.
- 03-tolland-furniture: The review agent gave no answer on rule 7.
- 03-tolland-furniture: The review agent gave no answer on rule 8.
- 04-benning-hotels: insured_name: expected Benning Hotels, got None
- 04-benning-hotels: broker: expected Carrow Partners, got None
- 04-benning-hotels: business_type: expected Hotels, got None
- 04-benning-hotels: cover_requested: expected Property and general liability, got None
- 04-benning-hotels: received_date: expected 2026-12-30, got None
- 04-benning-hotels: start_date: expected 2027-03-15, got None
- 04-benning-hotels: stated_total: expected 38000000, got None
- 04-benning-hotels: place#1: expected Columbus, OH, got None
- 04-benning-hotels: insured_value#1: expected 12500000, got None
- 04-benning-hotels: year_built#1: expected 2004, got None
- 04-benning-hotels: sprinklers#1: expected yes, got None
- 04-benning-hotels: place#2: expected Cleveland, OH, got None
- 04-benning-hotels: insured_value#2: expected 10800000, got None
- 04-benning-hotels: year_built#2: expected 1996, got None
- 04-benning-hotels: sprinklers#2: expected yes, got None
- 04-benning-hotels: place#3: expected Pittsburgh, PA, got None
- 04-benning-hotels: insured_value#3: expected 9600000, got None
- 04-benning-hotels: year_built#3: expected 1988, got None
- 04-benning-hotels: sprinklers#3: expected yes, got None
- 04-benning-hotels: place#4: expected Indianapolis, IN, got None
- 04-benning-hotels: insured_value#4: expected 5100000, got None
- 04-benning-hotels: year_built#4: expected 2012, got None
- 04-benning-hotels: sprinklers#4: expected yes, got None
- 04-benning-hotels: claim_date#1: expected 2022-08-19, got None
- 04-benning-hotels: claim_cause#1: expected Kitchen fire, got None
- 04-benning-hotels: claim_paid#1: expected 47300, got None
- 04-benning-hotels: claim_date#2: expected 2025-01-08, got None
- 04-benning-hotels: claim_cause#2: expected Guest slip and fall, got None
- 04-benning-hotels: claim_paid#2: expected 13900, got None
- 04-benning-hotels: set aside insured_name = Benning Hotels: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside broker = Carrow Partners: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside business_type = Hotels: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside cover_requested = Property and general liability: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside start_date = 2027-03-15: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside start_date = 2027-03-15: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside stated_total = 38000000: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside stated_total = 38000000: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside received_date = 2026-12-30: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside place = Columbus, OH: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside insured_value = 12500000: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside year_built = 2004: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside sprinklers = yes: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside place = Cleveland, OH: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside insured_value = 10800000: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside year_built = 1996: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside sprinklers = yes: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside place = Pittsburgh, PA: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside insured_value = 9600000: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside year_built = 1988: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside sprinklers = yes: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside place = Indianapolis, IN: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside insured_value = 5100000: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside year_built = 2012: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside sprinklers = yes: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside claim_date = 2022-08-19: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside claim_cause = Kitchen fire: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside claim_paid = 47300: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside claim_date = 2025-01-08: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside claim_cause = Guest slip and fall: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: set aside claim_paid = 13900: The quoted words are not in the file, or not where the reader said.
- 04-benning-hotels: sprinklers#1: expected yes, got None
- 04-benning-hotels: sprinklers#2: expected yes, got None
- 04-benning-hotels: sprinklers#3: expected yes, got None
- 04-benning-hotels: sprinklers#4: expected yes, got None
- 04-benning-hotels: sprinklers#1: expected yes, got None
- 04-benning-hotels: sprinklers#2: expected yes, got None
- 04-benning-hotels: sprinklers#3: expected yes, got None
- 04-benning-hotels: sprinklers#4: expected yes, got None

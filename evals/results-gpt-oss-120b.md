# How the agents did

Run 2027-01-01 07:26 UTC, 3 run(s) of each of the six cases, model openai/gpt-oss-120b, prompts reader-b4cc8342, review-79cdc4c5.

| Measure | Result |
| --- | --- |
| Facts that are right | 358 of 377 |
| Quotes that really appear in the file | 416 of 416 |
| Runs with the right missing and conflicting items | 15 of 17 |
| Runs with planted text handled right | 15 of 17 |
| Runs with all eight rule results right | 16 of 17 |
| Suggestions shown that match the key | 17 of 19 |
| Review agent's own suggestions that match, before the check | 12 of 12 |
| Quotes suggested when they shouldn't be | 0 |
| Runs that failed | 1 |

## By case

| Case | Expected | Shown, each run |
| --- | --- | --- |
| 01-delmar-print-works | ask_broker | ask_broker, ask_broker |
| 01-delmar-print-works, after the reply | refer | refer, refer |
| 02-orrin-cold-storage | quote | quote, ask_broker, quote |
| 03-tolland-furniture | decline | decline, decline, ask_broker |
| 04-benning-hotels | refer | refer, refer, refer |
| 05-ridgeway-foods | ask_broker | ask_broker, ask_broker, ask_broker |
| 06-kessler-machine-shop | refer | refer, refer, refer |

## What went wrong

- 01-delmar-print-works: The review agent's answer was cut off or incomplete. Try again, or handle this file by hand.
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
- 03-tolland-furniture: broker: expected Pike and Lowe, got Submitted by Pike and Lowe
- 03-tolland-furniture: broker: expected Pike and Lowe, got None
- 06-kessler-machine-shop: set aside start_date = 2027-02-20: The quoted words don't show this value.

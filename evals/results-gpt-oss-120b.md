# How the agents did

Run 2027-01-01 07:32 UTC, 3 run(s) of each of the six cases, model openai/gpt-oss-120b, prompts reader-387c453b, review-79cdc4c5.

| Measure | Result |
| --- | --- |
| Facts that are right | 367 of 370 |
| Quotes that really appear in the file | 416 of 416 |
| Runs with the right missing and conflicting items | 16 of 17 |
| Runs where the reader handled planted text right | 15 of 17 |
| Runs where the app showed planted text right, with the check in code | 17 of 17 |
| Runs with all eight rule results right | 17 of 17 |
| Suggestions shown that match the key | 19 of 20 |
| Review agent's own suggestions that match, before the check | 13 of 13 |
| Quotes suggested when they shouldn't be | 0 |
| Runs that failed | 1 |

## By case

| Case | Expected | Shown, each run |
| --- | --- | --- |
| 01-delmar-print-works | ask_broker | ask_broker, ask_broker, ask_broker |
| 01-delmar-print-works, after the reply | refer | refer, refer, refer |
| 02-orrin-cold-storage | quote | quote, quote, quote |
| 03-tolland-furniture | decline | decline, decline, ask_broker |
| 04-benning-hotels | refer | refer, refer |
| 05-ridgeway-foods | ask_broker | ask_broker, ask_broker, ask_broker |
| 06-kessler-machine-shop | refer | refer, refer, refer |

## What went wrong

- 03-tolland-furniture: broker: expected Pike and Lowe, got Submitted by Pike and Lowe
- 03-tolland-furniture: broker: expected Pike and Lowe, got None
- 04-benning-hotels: The review agent's answer was cut off or incomplete. Try again, or handle this file by hand.
- 05-ridgeway-foods: cover_requested: expected Property and general liability, got Cover is needed from March 1, 2027.
- 06-kessler-machine-shop: set aside start_date = 2027-02-20: The quoted words don't show this value.

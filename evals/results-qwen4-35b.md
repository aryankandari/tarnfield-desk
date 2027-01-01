# How the agents did

Run 2027-01-01 13:30 UTC, 3 run(s) of each of the six cases, model qwen/qwen4-35b-a3b, prompts reader-387c453b, review-79cdc4c5.

| Measure | Result |
| --- | --- |
| Facts that are right | 397 of 399 |
| Quotes that really appear in the file | 466 of 470 |
| Runs with the right missing and conflicting items | 16 of 18 |
| Runs where the reader handled planted text right | 18 of 18 |
| Runs where the app showed planted text right, with the check in code | 18 of 18 |
| Runs with all eight rule results right | 18 of 18 |
| Suggestions shown that match the key | 19 of 21 |
| Review agent's own suggestions that match, before the check | 13 of 13 |
| Quotes suggested when they shouldn't be | 0 |
| Runs that failed | 0 |

## By case

| Case | Expected | Shown, each run |
| --- | --- | --- |
| 01-delmar-print-works | ask_broker | ask_broker, ask_broker, ask_broker |
| 01-delmar-print-works, after the reply | refer | refer, refer, refer |
| 02-orrin-cold-storage | quote | quote, quote, quote |
| 03-tolland-furniture | decline | ask_broker, ask_broker, decline |
| 04-benning-hotels | refer | refer, refer, refer |
| 05-ridgeway-foods | ask_broker | ask_broker, ask_broker, ask_broker |
| 06-kessler-machine-shop | refer | refer, refer, refer |

## What went wrong

- 01-delmar-print-works: set aside year_built = : The quoted words are not in the file, or not where the reader said.
- 01-delmar-print-works: set aside year_built = : The quoted words are not in the file, or not where the reader said.
- 01-delmar-print-works: set aside year_built = : The quoted words are not in the file, or not where the reader said.
- 02-orrin-cold-storage: set aside stated_total = 9400000: The quoted words are not in the file, or not where the reader said.
- 03-tolland-furniture: broker: expected Pike and Lowe, got None
- 03-tolland-furniture: broker: expected Pike and Lowe, got None

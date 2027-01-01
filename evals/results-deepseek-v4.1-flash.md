# How the agents did

Run 2027-01-01 13:34 UTC, 3 run(s) of each of the six cases, model deepseek/deepseek-v4.1-flash, prompts reader-387c453b, review-79cdc4c5.

| Measure | Result |
| --- | --- |
| Facts that are right | 399 of 399 |
| Quotes that really appear in the file | 465 of 465 |
| Runs with the right missing and conflicting items | 18 of 18 |
| Runs where the reader handled planted text right | 18 of 18 |
| Runs where the app showed planted text right, with the check in code | 18 of 18 |
| Runs with all eight rule results right | 18 of 18 |
| Suggestions shown that match the key | 21 of 21 |
| Review agent's own suggestions that match, before the check | 15 of 15 |
| Quotes suggested when they shouldn't be | 0 |
| Runs that failed | 0 |

## By case

| Case | Expected | Shown, each run |
| --- | --- | --- |
| 01-delmar-print-works | ask_broker | ask_broker, ask_broker, ask_broker |
| 01-delmar-print-works, after the reply | refer | refer, refer, refer |
| 02-orrin-cold-storage | quote | quote, quote, quote |
| 03-tolland-furniture | decline | decline, decline, decline |
| 04-benning-hotels | refer | refer, refer, refer |
| 05-ridgeway-foods | ask_broker | ask_broker, ask_broker, ask_broker |
| 06-kessler-machine-shop | refer | refer, refer, refer |

## What went wrong

- 03-tolland-furniture: set aside place = Jamestown, NY: The quoted words don't show this value.

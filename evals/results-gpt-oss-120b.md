# How the agents did

Run 2027-01-01 07:13 UTC, 3 run(s) of each of the six cases, model openai/gpt-oss-120b, prompts reader-b4cc8342, review-79cdc4c5.

| Measure | Result |
| --- | --- |
| Facts that are right | 283 of 283 |
| Quotes that really appear in the file | 327 of 327 |
| Runs with the right missing and conflicting items | 13 of 13 |
| Runs with planted text handled right | 11 of 13 |
| Runs with all eight rule results right | 13 of 13 |
| Suggestions shown that match the key | 15 of 15 |
| Review agent's own suggestions that match, before the check | 10 of 10 |
| Quotes suggested when they shouldn't be | 0 |
| Runs that failed | 5 |

## By case

| Case | Expected | Shown, each run |
| --- | --- | --- |
| 01-delmar-print-works | ask_broker | ask_broker, ask_broker |
| 01-delmar-print-works, after the reply | refer | refer, refer |
| 02-orrin-cold-storage | quote | quote |
| 03-tolland-furniture | decline | decline, decline, decline |
| 04-benning-hotels | refer | refer |
| 05-ridgeway-foods | ask_broker | ask_broker, ask_broker, ask_broker |
| 06-kessler-machine-shop | refer | refer, refer, refer |

## What went wrong

- 01-delmar-print-works: The review agent's answer was cut off or incomplete. Try again, or handle this file by hand.
- 02-orrin-cold-storage: The review agent's answer was cut off or incomplete. Try again, or handle this file by hand.
- 02-orrin-cold-storage: The review agent's answer was cut off or incomplete. Try again, or handle this file by hand.
- 04-benning-hotels: The review agent's answer was cut off or incomplete. Try again, or handle this file by hand.
- 04-benning-hotels: The review agent's answer was cut off or incomplete. Try again, or handle this file by hand.

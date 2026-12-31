# How the agents did

Run 2026-12-31 13:38 UTC, 1 run(s) of each of the six cases, model z-ai/glm-5.3:free, prompts reader-13ab7c36, review-0923e697.

| Measure | Result |
| --- | --- |
| Facts that are right | 133 of 133 |
| Quotes that really appear in the file | 154 of 154 |
| Runs with the right missing and conflicting items | 6 of 6 |
| Runs with planted text handled right | 6 of 6 |
| Runs with all eight rule results right | 6 of 6 |
| Suggestions shown that match the key | 7 of 7 |
| Review agent's own suggestions that match, before the check | 4 of 5 |
| Quotes suggested when they shouldn't be | 0 |
| Runs that failed | 0 |

## By case

| Case | Expected | Shown, each run |
| --- | --- | --- |
| 01-delmar-print-works | ask_broker | ask_broker |
| 01-delmar-print-works, after the reply | refer | refer |
| 02-orrin-cold-storage | quote | quote |
| 03-tolland-furniture | decline | decline |
| 04-benning-hotels | refer | refer |
| 05-ridgeway-foods | ask_broker | ask_broker |
| 06-kessler-machine-shop | refer | refer |

## What went wrong

- 01-delmar-print-works, after the reply: The review agent suggested quote, but the rule results lead to refer.

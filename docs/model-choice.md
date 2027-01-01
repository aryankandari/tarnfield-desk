# Why this model

**We chose NVIDIA's Nemotron 3.5 Super.** It was the only model with no mistakes and no failed runs over three runs of every sample. It costs about half a cent per submission, and its weights are open, so Tarnfield could later run it on its own servers.

## Measured, January 1, 2027

Three runs of each of the six samples, with the same prompts, checks and answer key.

| | Nemotron 3.5 Super (chosen) | gpt-oss-120b |
| --- | --- | --- |
| Facts right | **399 of 399** | 367 of 370 |
| Quotes that really appear in the file | 452 of 452 | 416 of 416 |
| Suggestions shown that match the key | **21 of 21** | 19 of 20 |
| Reader handled planted text right | **18 of 18** | 15 of 17 |
| Quotes suggested when they shouldn't be | 0 | 0 |
| Runs that failed | **0 of 18** | 1 of 18 |
| Typical time per call: reader, review agent | 12 s, 11 s | 10 s, 6 s |
| Cost per submission, one call to each agent | $0.006 | $0.0014 |

GLM 5.3 was tried once, on December 31, with an earlier prompt: 133 of 133 facts right, and one wrong suggestion that code caught. It isn't compared above because the conditions differed.

**Why not the cheaper one?** gpt-oss-120b costs about a quarter as much, but it made small reading mistakes and had a failed run. At this volume the difference is about $5 a month, which is less than the time lost to one avoidable email to a broker.

## Cost at Tarnfield's volume, estimated

For the 1,200 submissions a month in the brief, with one call to each agent per submission. Files sent back or run again would add to this.

| Option | Per month | Basis |
| --- | --- | --- |
| gpt-oss-120b, hosted | about $2 | What we paid per call |
| **Nemotron 3.5 Super, hosted** | **about $7** | What we paid per call |
| Claude Haiku 5.5 | about $1 to $3 | List price, not tested |
| Claude Sonnet 5.6 | about $30 to $65 | List price, not tested |
| Claude Opus 5.6 | about $60 to $130 | List price, not tested |
| An open model on a rented graphics card, always on | about $250 to $650 | Hourly prices found online for a 24 GB card. Nemotron needs more than one |

The Claude rows use list prices on OpenRouter on January 1, 2027, and the range of tokens that other models used on these samples. We didn't run Claude, so we make no claim about its accuracy.

**Running the model in-house costs more, not less.** The reason to do it is privacy: broker files would never leave Tarnfield's systems.

## What these numbers don't show

- The six samples are short, tidy and written by us, and the prompts were improved after seeing them. Real files will be messier, so a pilot should score the model on real submissions first.
- The model isn't the only safeguard. Code checks every quote and tests every rule, and a person decides. When a model slipped in our tests, the app asked the broker, suggested a referral or stopped. It never suggested a wrong quote.

To repeat this: `MODEL=<name> MAX_MODEL_CALLS_PER_DAY=300 .venv/bin/python -m evals.score --out results-<name>`

# Why this model

**We chose Google's Gemma 4 31B.** Four of the seven models we scored made no mistakes, so accuracy alone couldn't decide it. Of those four, Gemma was the cheapest, the fastest, and the smallest whose size we know, which makes it the easiest to run on an insurer's own servers later.

![Cost against accuracy for each model](../evals/benchmark.svg)

## Measured, January 1, 2027

Three runs of each of the six samples, with the same files, prompts, checks and answer key.

| Model | Runs with no mistake | Cost a month | Seconds per submission | Open weights |
| --- | --- | --- | --- | --- |
| **Gemma 4 31B** (chosen) | **18 of 18** | **$1.21** | **8** | Yes |
| DeepSeek V4.1 Flash | 18 of 18 | $2.43 | 26 | Yes |
| Claude Haiku 5.5 | 18 of 18 | $3.25 | 18 | No |
| Nemotron 3.5 Super | 18 of 18 | $7.20 | 23 | Yes |
| Qwen4 35B | 16 of 18 | $1.25 | 22 | Yes |
| gpt-oss-120b | 14 of 18 | $1.68 | 16 | Yes |
| GLM 5.3 Flash | 13 of 18 | $1.17 | 8 | Yes |

Cost a month is the measured cost of one call to each agent, times the 1,200 submissions a month in the brief. Files read again or sent back would add to it. No model ever suggested a quote it shouldn't have. [The full benchmark](../evals/benchmark.md) has every measure.

## Why these things mattered

1. **No mistakes first.** An assistant has to put every mistake right, which costs far more than any of these models.
2. **Then privacy.** Gemma's weights are public under the Apache 2.0 licence and take about 63 GB, which can fit on one large graphics card. Running it in-house would cost more than these prices, not less. The reason to do it is that broker files would never leave the insurer.
3. **Then speed and cost.** Every model here is cheap. The fast one is nicer to use.

Larger Claude models weren't tested. At OpenRouter's list prices on that day, Claude Sonnet 5.6 would cost roughly $30 to $65 a month and Claude Opus 5.6 roughly $60 to $130, and a cheaper model already made no mistakes here.

## What these numbers don't show

- **They don't rank the top four.** All four were perfect on six short, tidy samples that we wrote, with prompts improved on those samples. Real files are messier, so a pilot should run this benchmark on real submissions before settling on a model.
- **Gemma explains itself briefly,** often in one sentence. If underwriters want more, that is a prompt change to make and score.
- **The model isn't the only safeguard.** Code checks every quote and tests every rule, and a person decides. When a model slipped, the app asked the broker, suggested a referral or stopped.

To add a model: `MODEL=<name> MAX_MODEL_CALLS_PER_DAY=300 .venv/bin/python -m evals.score --out results-<name>`, add its name to `evals/benchmark.py`, then run `.venv/bin/python -m evals.benchmark`. Set `MODEL_EFFORT=medium` for models that have that setting.

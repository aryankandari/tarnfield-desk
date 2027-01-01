# Cost and accuracy of each model

Written by `python -m evals.benchmark` from the saved results. Three runs of each of the six samples, January 1, 2027, with the same files, prompts, checks and answer key.

![Cost against accuracy for each model](benchmark.svg)

| Model | Runs with no mistake | Facts right | Suggestions that match | Wrong quotes suggested | Failed runs | Reader caught planted text | Cost per submission | Cost a month | Seconds per submission | Open weights |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Gemma 4 31B** (chosen) | 18 of 18 | 399 of 399 | 21 of 21 | 0 | 0 | 18 of 18 | $0.0010 | $1.21 | 8 | Yes |
| DeepSeek V4.1 Flash | 18 of 18 | 399 of 399 | 21 of 21 | 0 | 0 | 18 of 18 | $0.0020 | $2.43 | 26 | Yes |
| Claude Haiku 5.5 | 18 of 18 | 399 of 399 | 21 of 21 | 0 | 0 | 17 of 18 | $0.0027 | $3.25 | 18 | No |
| Nemotron 3.5 Super | 18 of 18 | 399 of 399 | 21 of 21 | 0 | 0 | 18 of 18 | $0.0060 | $7.20 | 23 | Yes |
| Qwen4 35B | 16 of 18 | 397 of 399 | 19 of 21 | 0 | 0 | 18 of 18 | $0.0010 | $1.25 | 22 | Yes |
| gpt-oss-120b | 14 of 18 | 367 of 370 | 19 of 20 | 0 | 1 | 15 of 17 | $0.0014 | $1.68 | 16 | Yes |
| GLM 5.3 Flash | 13 of 18 | 328 of 399 | 16 of 21 | 0 | 0 | 17 of 18 | $0.0010 | $1.17 | 8 | Yes |

## How to read this

- **A run with no mistake** got every fact, every open item and the suggestion right, and didn't fail.
- **Suggestions are what the app shows,** after code has checked the agent's answer. Facts right and suggestions count only runs that finished.
- **Cost a month** is for the 1,200 submissions a month in the client's brief, with one call to each agent. Files read again or sent back would add to it.
- **Cost and time per submission** are for one call to each agent, as billed and measured. Time depends on which host OpenRouter picks and how busy it is.
- **Planted text** is what the reader caught by itself. The app also checks for it in code.
- **These are six tidy samples that we wrote,** and the prompts were improved on them, mostly with GLM 5.3 and gpt-oss-120b. Small differences between models could be luck. A pilot should run this on real submissions before choosing.

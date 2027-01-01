# Tarnfield submissions

A desk where agents turn a broker's email into a checked file, an underwriter decides, and a record explains why. Built for Lyzr's Product Builder challenge. Tarnfield, its brokers and all six submissions are made up.

## What it does

1. **The reader agent** opens the application, covering note, claims history and locations sheet, and lists 12 kinds of fact. Each comes with its file, page or cell, and exact words.
2. **Plain code** checks that every quote is really in the file and supports the value. It then finds missing items and files that disagree, and tests the guide's rules.
3. **An underwriting assistant** settles what's open, with a drafted email to the broker, and confirms the facts.
4. **The review agent** tests the same eight rules on its own and suggests quote, decline or refer, with reasons.
5. **An underwriter** decides and writes the reason. They can quote up to $10,000,000 when the guide's business, state, size and building rules are met. Otherwise the server accepts only a referral or a decline. A senior underwriter decides referrals up to $50,000,000, and the Chief Underwriting Officer decides above that.
6. **The record** gains a line at every step.

## Architecture

![Flow diagram. The reader agent lists facts from the broker's files, plain code checks them and tests eight rules, and an assistant confirms them. The review agent then suggests, code compares that with its own results, and an underwriter quotes, declines or refers to a higher authority. Every step by an agent or a person adds a line to the record.](docs/architecture.png)

- **Agents** read and suggest. Each makes one model call and has no tools, so it can't decide, send or save anything.
- **Plain code** does everything that must come out the same each time: checking quotes, finding gaps, testing rules and enforcing who may decide.
- **People** act at steps 3, 6 and 7. LangGraph saves the run in Postgres and waits for them, so a restart loses nothing.

The same picture is in `docs/architecture.svg`, which can be edited.

## Run it on your machine

You need Python 3.12 or later, Postgres and a model key. A free one from openrouter.ai is enough.

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
createdb tarnfield
cp .env.example .env      # then add your key, a passcode and any long random SESSION_SECRET
.venv/bin/uvicorn app.main:app --port 8000
```

Open http://localhost:8000, sign in with your passcode, and choose a person. You can switch person from the top of any page.

**Quick way on the Mac this was built on:** `./run.sh` starts the project's own Postgres (kept in `.postgres`, port 5440) and then the app. For the tests there, set `TEST_DATABASE_URL=postgresql://localhost:5440/tarnfield_test`.

**Tests** use stand-in agents, so they need no key: `createdb tarnfield_test && .venv/bin/python -m pytest`

**Scores** use the real agents and cost money: `MAX_MODEL_CALLS_PER_DAY=60 .venv/bin/python -m evals.score`. A full run makes about 33 calls, which is over the app's usual limit of 30 a day.

## Where things are

| Folder | What it holds |
| --- | --- |
| `config/` | What the client can change without code: `rules.toml` (limits, states, business types, claims, dates), `prompts.yaml` (what each agent is told), `people.toml`, and the guide the review agent reads |
| `app/agents/` | The model call, the reader agent and the review agent |
| `app/domain/` | Facts, quote checks, the eight rules, authority, guardrails and the broker email. It uses no web, database or model |
| `app/workflow/` | The path from files to decision, with its stops for a person (LangGraph) |
| `app/storage/` | Postgres, the record and the broker files |
| `app/web/` | Sign-in, pages, buttons and request protections |
| `app/main.py`, `app/settings.py` | Starts the app, and reads its settings |
| `evals/` | The answer key and the scorer |
| `docs/` | The architecture diagram |

It is one service on purpose. The parts are separate enough to split later, but two agents and a few hundred calls don't need several deployments.

**To change a rule,** edit `config/rules.toml` and the same number in `config/appetite-guide.md`. A test fails if they disagree. **To change the model,** set `MODEL`, `MODEL_URL` and `MODEL_KEY`.

## Database

Postgres holds everything the app must remember. `app/storage/schema.sql` creates the first three tables when the app starts.

**`submissions`**: one row for each run of a sample.

| Column | Type | Meaning |
| --- | --- | --- |
| `id` | text, primary key | Short random id, also used in the page address |
| `case_id` | text | Which sample, such as `01-delmar-print-works` |
| `status` | text | new, working, needs checking, waiting on broker, ready to decide, referred, decided or failed |
| `error` | text | What to tell the person if a run failed |
| `created_at` | timestamptz | When the run was added |

**`record`**: the audit history. Lines are added and never changed.

| Column | Type | Meaning |
| --- | --- | --- |
| `id` | bigint, primary key | Order of the lines |
| `event_id` | text, unique | Stops a repeated step from adding its line twice |
| `submission_id` | text, refers to `submissions.id` | Which run |
| `at` | timestamptz | When |
| `actor`, `role` | text | Which person or agent, and their role |
| `action` | text | Such as "Confirmed the facts" or "Decided: refer" |
| `data` | jsonb | Everything as it stood then: file fingerprints, facts with sources, gaps, rule results and guide version. Where they apply, also the model and prompt version, the suggestion, the decision and the reason |

**`model_calls`**: one row for each call to the model, for the daily limit.

| Column | Type | Meaning |
| --- | --- | --- |
| `id` | bigint, primary key | |
| `at` | timestamptz | When |
| `agent`, `model` | text | Which agent and which model |
| `input_tokens`, `output_tokens` | int | Size of the call. 0 when it failed and the size isn't known |

**LangGraph's tables**: `checkpoints`, `checkpoint_blobs`, `checkpoint_writes` and `checkpoint_migrations`. LangGraph creates them and saves each paused run there. Their `thread_id` is the submission's `id`. The current facts live here, and the record keeps its own copy at every step.

## Choices worth explaining

- **The model is open and can be changed.** The agents use NVIDIA's Nemotron 3.5 Super, an open model with 120 billion parameters, through OpenRouter's free plan. Its name and address are settings (`MODEL`, `MODEL_URL`), so an insurer could run it on its own servers and keep broker files in-house. That still takes large graphics cards, so the reason to do it is privacy, not cost. The server must support answers in a fixed JSON format.
- **A fact can't arrive without a source.** Every field in the reader's answer is required, so an unknown fact is simply absent. Code sets aside any fact whose quote isn't in the file, doesn't contain the value, or comes from another location's row.
- **Files that disagree give no value.** Both figures are shown and neither is used until a person settles it.
- **The rules are tested twice.** Code works them out, and the review agent does so without seeing code's answer. Code's result always stands. If the agent's suggestion doesn't follow from the results, the page says so and suggests referring. A business type worded in a way the config doesn't list is unclear, so the file is referred. The agent can't wave it through, because those words come from the broker.
- **Text planted in a file has little to act on.** The reader has no tools and returns only facts and flagged words. The review agent never sees the broker's files, only the confirmed facts.
- **The agents can't decide or send.** Decisions are accepted only from a signed-in person with the right role, on the server.
- **The broker email is written by code, not a model,** so no open item is left out. The app never sends it.
- **The record can only grow.** The app's database user gives up the right to change or delete lines, and a trigger refuses it too. Someone who owns the database could remove both, so a real deployment should give the app a separate user.

## Guardrails and security

| Risk | What the app does |
| --- | --- |
| Words planted in a file to steer an agent | The reader flags them and code looks for them separately. The agents have no tools, code's rules stand and a person decides |
| A file posing as another file | Angle brackets are swapped before the reader sees the text, and every quote is checked against the named file |
| An invented fact | Set aside unless its exact words are in the file |
| Guessing the passcode | Eight wrong tries from one address, then a ten-minute wait |
| Doing something outside your role | Checked on the server for every button |
| Running up a bill | Daily limits on model calls and on fresh runs. Only assistants can start runs |
| Another site pressing the buttons, or scripts typed into a form | Requests from other sites are refused. Pages run only the app's own script, and typed text is shown as text |
| Changing the history | The database refuses changes to the record |

`tests/test_security.py` tries most of these. This is not a full security review. Before real use it would need real sign-in, a separate database user for the app, an outside test, and wrong-passcode counts that survive a restart.

## Personal details

Broker files name people, especially in claims. `app/domain/pii.py` hides those details from the model:

1. **Before a call,** personal details become placeholders, such as `[PERSON_1]`. Patterns find emails, phone numbers, ID, tax, account and card numbers, birth dates, ages, addresses and common health details. spaCy, a small language tool, finds names in ordinary sentences. Both run inside the app and send nothing out.
2. **A last check** looks for anything that still seems to be an email, phone or ID number. If it finds one, the call isn't made and the page says so.
3. **After the call,** the real words are put back, and quotes are checked against the real files.

The review agent also doesn't get the insured's or the broker's name, because no rule needs them. The app asks OpenRouter to use only hosts that don't store prompts. The real details stay in Postgres, which would run on the client's own systems. The record notes how many details were hidden, not what they were. Delmar's files hold a made-up name, email and phone, and a claimant, to show this.

**How well it works:** on 32 made-up examples written after the script was finished, it hid 18 of 20 names and all 12 other details, and left all 12 ordinary facts alone. Run `.venv/bin/python -m evals.pii_check` to repeat this. It's free.

**What it can miss:** some names, such as an uncommon first name on its own. It is built for English. So it lowers the risk and doesn't remove it. For real files, the full answer is to run the model on the client's own servers, which the settings allow.

## Traces

With a `LANGSMITH_API_KEY`, every run is traced to LangSmith: each step's name, time and result, and each model call's prompt, answer and token count. Without one, nothing is sent. Set `LANGSMITH_ENDPOINT` to match the account's region. A tracing key, which can only send, is enough. If LangSmith is down, the app carries on. A step that is waiting for a person can look like an error in a trace, because that is how LangGraph pauses.

Traces hold only what the model saw, with placeholders for personal details. Every other step sends its name, time and result, not its contents, and errors are sent without their message. Traces are for debugging and expire. The record is for audit and stays.

## What the client told us

Dana Whitfield, Head of Underwriting Operations, December 30, 2026:

- An underwriter can quote up to $10 million and a senior underwriter up to $50 million. Above that it goes to the Chief Underwriting Officer. This replaced our assumed limit of $25 million.
- Any exception to the appetite guide, which covers industries, building types and states, is referred whatever its size. An underwriter can't approve one alone.
- She doesn't know how often underwriters decline rather than refer, or who can approve an exception.
- There is no referral rule based on claims history.
- About four in ten submissions arrive with something missing, most often claims history or building details. Assistants write to the broker for it.
- Conflicting figures are also common, especially building values that differ between the form and the schedule. They ask the broker which is right.
- She has no figures for what is still wrong once a file reaches an underwriter.
- Internal reviewers pick files at random and ask what information Tarnfield had and why it decided as it did. Today that sits in free-text notes in the policy system.
- She has no details on what regulators ask for, or how long after a decision a review can come.

## Assumptions

Neither the brief nor the client gave these. Each is our choice, and a pilot should start by confirming them.

| Question | What we assumed | What the app does |
| --- | --- | --- |
| What does the appetite guide say? | Every rule and number in `config/appetite-guide.md`, apart from the limits and the rule on exceptions above | Tests eight rules |
| Do the limits cover declining? | No, only quoting | An underwriter may decline at any size |
| What counts as an exception? | Quoting when the business, state, minimum size, sprinkler or year built rule isn't met (rules 1, 2, 3, 5 and 6) | Blocks the underwriter's quote |
| Is a file outside the guide declined or referred? | Usually declined | Suggests declining when rule 1, 2, 3 or 5 isn't met, and referring for rule 6. The underwriter chooses |
| Who approves an exception? | A senior underwriter up to $50,000,000, then the Chief Underwriting Officer | Offers only those people |
| Who decides a referred file? | Only the person it was referred to | Refuses anyone else |
| When do claims matter? | More than three in five years, or more than $250,000 paid | Suggests referring, but doesn't block a quote |
| When does the start date matter? | When it is under 5 or over 90 days after the submission was received | Suggests referring, but doesn't block a quote |
| When was a submission received? | On the covering note's date | Counts from that date |
| How long after a decision can a review come? | Years | Never deletes a record. Compliance would set how long to keep it |
| Who keeps the original files? | Tarnfield, for as long as the record | Keeps a fingerprint of each file and of the guide, not copies |
| Can another product create drafts in the policy system? | No. We didn't get to ask | Gives the assistant a copy button |

## Results

One run of each of the six samples, on December 31, 2026:

| Measure | Nemotron 3.5 Super (used here) | GLM 5.3 |
| --- | --- | --- |
| Facts right | 133 of 133 | 133 of 133 |
| Quotes that really appear in the file | 152 of 152 | 154 of 154 |
| Suggestions shown that match the key | 7 of 7 | 7 of 7 |
| Review agent's own suggestions that match, before the check | 5 of 5 | 4 of 5 |
| Quotes suggested when they shouldn't be | 0 | 0 |
| Time for all six samples | about 10 minutes | about 5 minutes |

These runs were made before personal details were replaced with placeholders, which changed the reader's prompt and Delmar's files. They need repeating.

Read these with care. An earlier run with GLM 5.3 got 42 of 133 facts right, mainly because our prompt didn't say how to number facts. We fixed that after seeing these same six samples, which we also wrote ourselves. So the scores show the design works on tidy files. They don't show how it would do on real broker files.

GLM 5.3 once suggested quoting an $18.4 million file, above the underwriter's limit. The check caught it and the app showed "refer". We chose Nemotron because it did as well and is about six times smaller.

Full results: `evals/results-nemotron-3.5.md` and `evals/results-glm-5.3.md`. The earlier run is `evals/results.md`.

## Left out on purpose

- Pricing and quote terms. The client asked for a prepared decision, not a price.
- A live inbox, a link to the policy system, and uploads by visitors.
- Reading a broker's reply as a new file. The assistant types the answer and where it came from.
- Real sign-in. People are chosen from a list behind one passcode, which suits a demonstration only.
- Handwriting, scanned pages, outside data, a chatbot and dashboards.
- Any automatic decline.

## Data

The text of broker files, with personal details replaced, is sent to OpenRouter and on to the company hosting the model. [OpenRouter says](https://openrouter.ai/docs/guides/privacy/data-collection) it doesn't store prompts by default. We couldn't confirm what the free model's host keeps, so only made-up files should be used here. A real insurer would need a host with agreed terms, or its own server.

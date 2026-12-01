# MiroFish Reaction Test runner (TenderFind SA)

Private tools for running "Reaction Tests" with [MiroFish](https://github.com/666ghj/MiroFish): a simulated audience reacts to a client's ad, offer or announcement, then every simulated member is interviewed.

## Setup

1. Install MiroFish as its README describes (`npm run setup:all`), with a `.env` that points `LLM_BASE_URL` at an OpenAI-compatible API (we use Groq) and sets `ZEP_API_KEY`.
2. Apply the local fixes:
   ```bash
   MIROFISH/backend/.venv/bin/python apply_fixes.py MIROFISH
   ```
3. Start the backend: `cd MIROFISH && npm run backend`

## Run a test

```bash
cd MIROFISH
backend/.venv/bin/python /path/to/reaction_test.py SEED.md "WHAT TO SIMULATE" OUT_DIR --rounds 10 --agents-per-hour 4
```

`SEED.md` describes the message being tested, the market and the kinds of people in the audience. Results land in `OUT_DIR/results.md` and `results.json`.

## Run an A/B offer test

`ab_offer_test.py` shows a shopper panel two offers, lets them discuss on a simulated forum, interviews every
panel member with the same structured question (choice, likelihood per offer, biggest hesitation, headline),
tallies the answers and runs MiroFish's ReportAgent.

```bash
cd MIROFISH
backend/.venv/bin/python /path/to/ab_offer_test.py SEED.txt OUT_DIR --offers offers.json \
  --rounds 3 --agents-per-hour 12 --interview-types Consumer --interview-model openai/gpt-oss-20b
```

MiroFish creates one simulated member per person in the knowledge graph, so a 100-member panel needs a
100-person roster in the seed. See `client_audits/` for a full worked example (seed, offers, outputs, client report).

### Groq free tier settings

The free tier allows about 8,000 tokens per minute and 200,000 tokens per day per model (1,000 output
tokens per minute on some models). Add these to MiroFish's `.env` after running `apply_fixes.py`:

```
ONTOLOGY_MAX_TEXT_CHARS=16000
SIM_LLM_CONCURRENCY=2
CAMEL_RETRY_ATTEMPTS=8
CAMEL_RETRY_DELAY=15
REPORT_AGENT_MAX_TOOL_CALLS=3
REPORT_AGENT_MAX_REFLECTION_ROUNDS=1
REPORT_TOOL_RESULT_MAX_CHARS=2000
REPORT_PREV_SECTION_MAX_CHARS=1200
REPORT_MAX_TOKENS=900
```

Spread a large run across models. 124 LLM-written personas used up a whole day's tokens on
`openai/gpt-oss-120b`, so the simulation and the report ran on `qwen/qwen3.8-27b` and the interviews on
`openai/gpt-oss-20b`.

## Rules

- Only use material the client plans to make public. No personal data (POPIA).
- Results are a rehearsal, not a forecast. Report patterns that repeat, not single comments.

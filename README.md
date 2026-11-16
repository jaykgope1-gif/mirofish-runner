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

## Rules

- Only use material the client plans to make public. No personal data (POPIA).
- Results are a rehearsal, not a forecast. Report patterns that repeat, not single comments.

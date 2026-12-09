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

## Run a client offer audit (default path, one command)

```bash
python3 run_fast_audit.py BRAND_RESEARCH.txt offers.json client_audits/BRAND
```

`BRAND_RESEARCH.txt` holds the brand, product, price, current promo, delivery terms and public reviews.
`offers.json` holds the two offers and the interview question (copy `client_audits/offers.json`).
The script then:

1. installs MiroFish next to this repo if it is missing (`git clone` + `uv sync`) and runs `apply_fixes.py`;
2. adds the free-tier settings and the per-stage model split below to `MiroFish/.env`, keeping anything already set;
3. appends a synthetic panel of fictional South African shoppers to the research (`--panel 100`, seven
   buyer types, `--category skincare`), because MiroFish creates one simulated member per person in the seed;
4. starts the backend and runs `ab_offer_test.py` end to end, then stops the backend. That covers the knowledge
   graph, personas (with rate-limited personas repaired from the roster), forum rounds with both offers posted
   by the brand, structured interviews of every roster shopper, objection labels, tallies and the ReportAgent.

Outputs land in `OUT/simulation_output/`: `tally.json` (choice %, likelihoods, objection %, per buyer type),
`interviews.json`, `results.json` (forum posts) and `report.md` (ReportAgent).
Render a client report with `tools/render_pdf.sh report.md report.pdf` (A4, prints the page count).

### Model split and free-tier settings

Groq's free tier allows about 8,000 tokens per minute and **200,000 tokens per day per model**, with
1,000 output tokens per minute on `qwen`. One model for everything runs out mid-audit, so each stage
has its own model:

| Stage | Model | `.env` key |
|---|---|---|
| Ontology, personas, simulation config | `openai/gpt-oss-120b` | `LLM_MODEL_NAME` |
| Forum rounds | `qwen/qwen3.8-27b` | `SIM_LLM_MODEL_NAME` |
| ReportAgent | `qwen/qwen3.8-27b` | `REPORT_LLM_MODEL_NAME` |
| Interviews and objection labels | `openai/gpt-oss-20b` | `--interview-model` |
| Personas once `gpt-oss-120b`'s daily quota runs out | `openai/gpt-oss-safeguard-20b` | `PROFILE_FALLBACK_MODELS` |

Keep the ontology on `gpt-oss-120b`: `qwen` truncates the ontology JSON, and `gpt-oss-20b` fails Groq's JSON mode on it.
`--profile-model`, `--sim-model` and `--report-model` override a stage for one run only.

124 personas need about 370k tokens, more than one model's daily quota: on 9 Dec, 54 of 124 fell back to
two-line rule-based profiles after `gpt-oss-120b` ran out. Fix 9 in `apply_fixes.py` moves persona writing to the
models in `PROFILE_FALLBACK_MODELS` (comma-separated) when a daily limit is hit, before falling back to rules.

A 100-shopper audit uses roughly a full day of `gpt-oss-120b` (personas), about half a day of `qwen` and two
thirds of a day of `gpt-oss-20b`. That is one audit per day on the free tier; a 500-shopper audit needs a paid tier.
`run_fast_audit.py` writes these throttling settings (the patches in `apply_fixes.py` read them):

```
ONTOLOGY_MAX_TEXT_CHARS=16000        SIM_LLM_CONCURRENCY=2        CAMEL_RETRY_ATTEMPTS=8
CAMEL_RETRY_DELAY=15                 REPORT_AGENT_MAX_TOOL_CALLS=3 REPORT_AGENT_MAX_REFLECTION_ROUNDS=1
REPORT_TOOL_RESULT_MAX_CHARS=2000    REPORT_PREV_SECTION_MAX_CHARS=1200  REPORT_MAX_TOKENS=900
```

### Running the steps by hand

`ab_offer_test.py` can resume part-way: `--stop-after-prepare`, `--project PROJECT_ID` (reuse a built graph),
`--sim SIMULATION_ID` (reuse prepared personas), `--skip-sim` (interview and report only), `--skip-report`.
See its docstring. `client_audits/` holds the full Fundamentals Skincare example: seed, offers, outputs,
client report and outreach.

### Keys

MiroFish reads `LLM_API_KEY` and `ZEP_API_KEY` from `MiroFish/.env`, outside this repo. In a Claude Code
cloud session the network proxy injects the real Groq and Zep keys, so placeholders work there. Locally,
put real keys in `MiroFish/.env`. This repo's `.gitignore` blocks `.env` files; never commit keys.

## Rules

- Only use material the client plans to make public. No personal data (POPIA).
- Results are a rehearsal, not a forecast. Report patterns that repeat, not single comments.

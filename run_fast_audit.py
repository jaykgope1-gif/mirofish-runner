"""One-command offer audit: research file + two offers in, shopper reactions, tallies and a MiroFish report out.

  python3 run_fast_audit.py BRAND_RESEARCH.txt offers.json client_audits/BRAND [--panel 100] [--category skincare]

What it does, in order:
  1. Makes sure MiroFish is installed next to this repo (clones it and runs `uv sync` if missing).
  2. Runs apply_fixes.py (all local patches; safe to repeat).
  3. Adds the free-tier settings and the per-stage model split to MiroFish/.env (keeps anything already set):
       personas + ontology  -> openai/gpt-oss-120b  (LLM_MODEL_NAME)
       forum rounds         -> qwen/qwen3.8-27b     (SIM_LLM_MODEL_NAME)
       ReportAgent          -> qwen/qwen3.8-27b     (REPORT_LLM_MODEL_NAME)
       interviews + labels  -> openai/gpt-oss-20b   (direct calls from ab_offer_test.py)
  4. Builds OUT_DIR/seed_packet.txt: your research plus a synthetic, fictional panel of shoppers (one per
     simulated member; MiroFish creates one member per person it finds in the seed). No real people (POPIA).
  5. Starts the MiroFish backend with those settings, runs ab_offer_test.py end to end, stops the backend.

Token budget (Groq free tier, per model per day): a 100-shopper panel uses roughly a full day of
gpt-oss-120b for personas, about half a day of qwen and about two thirds of a day of gpt-oss-20b.
Run one 100-shopper audit per day on the free tier, or use a paid tier for bigger panels.

offers.json is described in ab_offer_test.py; see client_audits/offers.json for a worked example.
"""
import argparse, os, random, subprocess, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_MIROFISH = os.path.join(os.path.dirname(HERE), "MiroFish")

# Settings that kept a 124-member run inside Groq's free tier (see README "Groq free tier settings").
ENV_DEFAULTS = {
    "LLM_BASE_URL": "https://api.groq.com/openai/v1",
    "LLM_MODEL_NAME": "openai/gpt-oss-120b",
    "SIM_LLM_MODEL_NAME": "qwen/qwen3.8-27b",
    "REPORT_LLM_MODEL_NAME": "qwen/qwen3.8-27b",
    "ONTOLOGY_MAX_TEXT_CHARS": "16000",
    "SIM_LLM_CONCURRENCY": "2",
    "CAMEL_RETRY_ATTEMPTS": "8",
    "CAMEL_RETRY_DELAY": "15",
    "REPORT_AGENT_MAX_TOOL_CALLS": "3",
    "REPORT_AGENT_MAX_REFLECTION_ROUNDS": "1",
    "REPORT_TOOL_RESULT_MAX_CHARS": "2000",
    "REPORT_PREV_SECTION_MAX_CHARS": "1200",
    "REPORT_MAX_TOKENS": "900",
}

# ---------------------------------------------------------------- synthetic South African shopper panel
FIRST = ("Thandiwe Sipho Lerato Naledi Ayanda Zanele Bongani Kagiso Palesa Nomvula Refilwe Lindiwe Thabo Mpho Busisiwe "
         "Nandi Khanyisile Precious Tshepo Dineo Anele Sibusiso Nokuthula Lwazi Zinhle Amahle Unathi Siyabonga Karabo "
         "Boitumelo Ntombi Onalenna Keabetswe Masego Tumi Nolwazi Andile Yolanda Liezl Annelie Marike Chantelle Riaan "
         "Elmarie Jaco Carla Bianca Megan Jessica Kirsten Tamryn Courtney Jade Kayla Shannon Nicole Ashleigh Priya Kavitha "
         "Shalini Anisha Reshma Yusuf Fatima Aaliyah Zaheera Raeesa Tasneem Nabeela Shireen Ruwayda Gugu Hlengiwe Mbali "
         "Sindisiwe Nosipho Phumzile Thulisile Vuyo Xolani Sinazo Asanda Ziyanda Lusanda Babalwa Noluthando Olwethu Pamela "
         "Grace Faith Rose Joy Lindo Neo Tebogo Katlego Rorisang Lebo Mandisa Zodwa").split()
LAST = ("Dlamini Nkosi Mokoena Ndlovu Khumalo Mthembu Zulu Mahlangu Molefe Sithole Naidoo Pillay Govender Moodley Botha "
        "Pretorius Nel Smith Jacobs Adams Petersen Hendricks Williams Cele Mabaso Ngcobo Tshabalala Modise Maseko Mabuza "
        "Baloyi Chauke Mathebula Makhubela Ntuli Gumede Mbatha Majola Ismail Patel Essop Fourie Venter Coetzee Kruger Steyn "
        "Daniels Mokwena Radebe").split() + ["van der Merwe"]
PLACES = [("Soweto, Johannesburg", "Gauteng"), ("Sandton, Johannesburg", "Gauteng"), ("Midrand", "Gauteng"), ("Tembisa", "Gauteng"),
          ("Centurion, Pretoria", "Gauteng"), ("Mamelodi, Pretoria", "Gauteng"), ("Randburg", "Gauteng"), ("Benoni", "Gauteng"),
          ("Umlazi, Durban", "KwaZulu-Natal"), ("Umhlanga, Durban", "KwaZulu-Natal"), ("Pietermaritzburg", "KwaZulu-Natal"),
          ("Chatsworth, Durban", "KwaZulu-Natal"), ("Richards Bay", "KwaZulu-Natal"), ("Khayelitsha, Cape Town", "Western Cape"),
          ("Bellville, Cape Town", "Western Cape"), ("Sea Point, Cape Town", "Western Cape"), ("Mitchells Plain, Cape Town", "Western Cape"),
          ("Stellenbosch", "Western Cape"), ("George", "Western Cape"), ("Gqeberha", "Eastern Cape"), ("East London", "Eastern Cape"),
          ("Mthatha", "Eastern Cape"), ("Bloemfontein", "Free State"), ("Polokwane", "Limpopo"), ("Thohoyandou", "Limpopo"),
          ("Mbombela", "Mpumalanga"), ("Rustenburg", "North West"), ("Mahikeng", "North West"), ("Kimberley", "Northern Cape")]
JOBS = ["university student", "call-centre agent", "nurse", "teacher", "junior accountant", "retail store manager", "software developer",
        "freelance makeup artist", "admin clerk", "marketing coordinator", "hairdresser", "bank teller", "stay-at-home parent",
        "small business owner", "HR officer", "pharmacy assistant", "graduate trainee", "personal trainer", "content creator",
        "office receptionist", "paralegal", "civil servant", "doctor", "engineer", "ride-hailing driver", "waiter",
        "social worker", "nail technician", "project manager", "data analyst"]
# (segment, share of panel, description). {cat} is the product category, e.g. "skincare".
SEGMENTS = [
    ("Deal hunter", 18, "Waits for Black Friday and payday sales; compares prices on Takealot, Clicks and Dis-Chem before buying; abandons carts when delivery fees appear."),
    ("{Cat} enthusiast", 14, "Follows {cat} creators on TikTok and Instagram, reads labels and ingredient lists, and already owns products from competing brands."),
    ("Festive gift buyer", 16, "Shopping for Christmas presents for family, a partner or a colleague's Secret Santa; needs gifts to arrive before 24 December; likes things that look gift-ready."),
    ("Sceptical first-timer", 14, "Has never bought from a small online {cat} brand; worries about fake reviews, couriers losing parcels and whether a local brand is legit; prefers buying in-store."),
    ("Tight-budget shopper", 14, "Every rand counts in December with school fees and January coming; uses cash-send, instant EFT or debit card."),
    ("Product-risk worrier", 10, "Has had a bad reaction or a disappointing purchase in this category before; wants reassurance, clear instructions and an easy return."),
    ("Convenience-first professional", 14, "Busy, time-poor and well paid; hates slow delivery and wants things in 2 days; will pay more for speed and certainty."),
]


def roster(n, category, seed=20261201):
    rng = random.Random(seed)
    cat = category.strip()
    pool = []
    for seg, share, desc in SEGMENTS:
        pool += [(seg.replace("{Cat}", cat.capitalize()), desc.replace("{cat}", cat))] * share
    pool = [pool[int(i * len(pool) / n)] for i in range(n)]  # keep the segment mix for any panel size
    rng.shuffle(pool)
    used, people = set(), []
    for seg, desc in pool:
        while True:
            name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
            if name not in used:
                used.add(name); break
        city, prov = rng.choice(PLACES)
        gender = rng.choice(["woman", "woman", "woman", "man"])
        budget = rng.choice([120, 150, 200, 250, 300, 400, 500, 700, 900])
        knows = rng.choice(["has bought from the brand once before", "has seen the brand's ads on Instagram but never bought",
                            "has never heard of the brand", "has seen the brand in a retail store"])
        pay = rng.choice(["pays by debit card", "prefers instant EFT (Ozow)", "uses a credit card",
                          "has had cards declined online before", "uses PayJustNow / pay-later"])
        # Keep this sentence shape: ab_offer_test.py reads it back to repair rate-limited profiles.
        job = rng.choice(JOBS)
        people.append(f"{name} is a {rng.randint(19, 54)}-year-old {gender} from {city}, {prov}, "
                      f"working as {'an' if job[0] in 'aeio' or job.startswith('HR') else 'a'} {job}. "
                      f"Shopper type: {seg}. {desc} {name} spends about R{budget} a month on {cat}, {knows}, and {pay}.")
    return people


# ---------------------------------------------------------------- environment and backend
def read_env(path):
    env = {}
    if os.path.exists(path):
        for line in open(path):
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1); env[k.strip()] = v.strip()
    return env


def write_env(path, values):
    lines = [l for l in (open(path).read().splitlines() if os.path.exists(path) else [])
             if not any(l.startswith(k + "=") for k in values)]
    lines += [f"{k}={v}" for k, v in values.items()]
    open(path, "w").write("\n".join(lines) + "\n")


def ensure_env(mf, overrides):
    """Add missing defaults to MiroFish/.env (kept), apply one-run model overrides (returned for restoring)."""
    path = os.path.join(mf, ".env")
    env = read_env(path)
    add = {k: v for k, v in ENV_DEFAULTS.items() if k not in env}
    for key in ("LLM_API_KEY", "ZEP_API_KEY"):
        if key not in env and not os.environ.get(key):
            # In a Claude Code cloud session the network proxy injects the real Groq/Zep keys; locally, put real keys here.
            add[key] = "placeholder_set_real_key_or_use_cloud_proxy"
            print(f"WARNING: {key} not set in {path}; wrote a placeholder (works only where a proxy injects credentials)")
    if add:
        write_env(path, add)
    env = read_env(path)
    restore = {k: env[k] for k, v in overrides.items() if v and env.get(k) != v}
    if restore:
        write_env(path, {k: overrides[k] for k in restore})
    return read_env(path), restore


def backend_up():
    try:
        urllib.request.urlopen("http://localhost:5001/api/simulation/list", timeout=3)
        return True
    except Exception:
        return False


def run(cmd, **kw):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True, **kw)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("research", help="brand research and offer facts (text/markdown); a shopper roster is appended")
    a.add_argument("offers", help="offers.json (requirement, brand_hint, posts, question, objection_categories)")
    a.add_argument("out", help="output folder, e.g. client_audits/brand_name")
    a.add_argument("--panel", type=int, default=100, help="number of synthetic shoppers (default 100)")
    a.add_argument("--category", default="skincare", help="product category used in shopper descriptions")
    a.add_argument("--country", default="South Africa")
    a.add_argument("--mirofish", default=os.environ.get("MIROFISH_DIR", DEFAULT_MIROFISH))
    a.add_argument("--profile-model", help="override LLM_MODEL_NAME (ontology, personas)")
    a.add_argument("--sim-model", help="override SIM_LLM_MODEL_NAME (forum rounds)")
    a.add_argument("--report-model", help="override REPORT_LLM_MODEL_NAME (ReportAgent)")
    a.add_argument("--interview-model", default="openai/gpt-oss-20b")
    a.add_argument("--rounds", type=int, default=3)
    a.add_argument("--agents-per-hour", type=int, default=12)
    a.add_argument("--skip-report", action="store_true")
    a.add_argument("--project", help="reuse a MiroFish project whose knowledge graph is already built (same seed)")
    a.add_argument("--rule-profiles", action="store_true",
                   help="write shopper profiles from the roster without a model; test/debug only (skews interview answers, see ab_offer_test.py)")
    o = a.parse_args()

    mf, out = os.path.abspath(o.mirofish), os.path.abspath(o.out)
    py = os.path.join(mf, "backend", ".venv", "bin", "python")
    if not os.path.isdir(mf):
        run(["git", "clone", "--depth", "1", "https://github.com/666ghj/MiroFish.git", mf])
    if not os.path.exists(py):
        run(["uv", "sync"], cwd=os.path.join(mf, "backend"))
    run([py, os.path.join(HERE, "apply_fixes.py"), mf])
    env, restore = ensure_env(mf, {"LLM_MODEL_NAME": o.profile_model, "SIM_LLM_MODEL_NAME": o.sim_model,
                          "REPORT_LLM_MODEL_NAME": o.report_model})
    print(f"models: personas={env['LLM_MODEL_NAME']} forum={env['SIM_LLM_MODEL_NAME']} "
          f"report={env['REPORT_LLM_MODEL_NAME']} interviews={o.interview_model}", flush=True)

    os.makedirs(out, exist_ok=True)
    seed = os.path.join(out, "seed_packet.txt")
    research = open(o.research, encoding="utf-8").read().rstrip()
    people = roster(o.panel, o.category)
    open(seed, "w", encoding="utf-8").write(
        f"{research}\n\nSHOPPER PANEL ({o.panel} fictional {o.country} online shoppers; synthetic, not real people)\n"
        + "\n\n".join(people) + "\n")
    print(f"seed: {seed} ({o.panel} shoppers)", flush=True)

    # Start a backend that has these .env settings loaded (restart one that is already running).
    started = None
    if backend_up():
        subprocess.run(["pkill", "-f", "python run.py"])
        time.sleep(3)
    log = open(os.path.join(out, "backend.log"), "w")
    started = subprocess.Popen([py, "run.py"], cwd=os.path.join(mf, "backend"), stdout=log, stderr=subprocess.STDOUT)
    for _ in range(60):
        if backend_up():
            break
        time.sleep(2)
    else:
        sys.exit("MiroFish backend did not start; see " + log.name)

    cmd = [py, os.path.join(HERE, "ab_offer_test.py"), seed, os.path.join(out, "simulation_output"),
           "--offers", os.path.abspath(o.offers), "--rounds", str(o.rounds), "--agents-per-hour", str(o.agents_per_hour),
           "--roster-only", "--interview-model", o.interview_model,
           "--classify-model", o.interview_model, "--country", o.country]
    if o.skip_report:
        cmd.append("--skip-report")
    if o.project:
        cmd += ["--project", o.project]
    if o.rule_profiles:
        cmd.append("--rule-profiles")
    try:
        run(cmd, cwd=mf, env={**os.environ, "MIROFISH_DIR": mf})
    finally:
        if started:
            started.terminate()
        if restore:  # model overrides apply to this run only
            write_env(os.path.join(mf, ".env"), restore)
    print(f"\nDone. Results: {out}/simulation_output/ (tally.json, interviews.json, results.json, report.md)")


if __name__ == "__main__":
    main()

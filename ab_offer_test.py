"""A/B offer test on MiroFish: a simulated shopper panel sees two offers, discusses them, and every
member is interviewed with the same structured question. Builds on reaction_test.py.

Usage (MiroFish backend running on :5001, run from the MiroFish folder or set MIROFISH_DIR):
  backend/.venv/bin/python ab_offer_test.py SEED.txt OUT_DIR --offers offers.json [--rounds 6] [--agents-per-hour 10]
  ... --stop-after-prepare          # build graph + shopper profiles, then stop (prints the simulation id)
  ... --sim SIMULATION_ID           # continue a prepared simulation (skips graph + profiles)
  ... --sim SIMULATION_ID --skip-sim  # only interview + report on a simulation that already ran

offers.json: {"requirement": "...", "brand_hint": "Fundamentals", "posts": ["Offer A text", "Offer B text"],
              "question": "structured interview question", "objection_categories": ["...", ...]}

Writes OUT_DIR/results.json, interviews.json, tally.json and report.md (MiroFish ReportAgent output).
For the one-command path with sensible free-tier defaults, use run_fast_audit.py.
"""
import argparse, collections, json, os, re, sys, time
from openai import OpenAI

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reaction_test import call, upload, wait, SIM_DIR  # noqa: E402

try:  # direct model calls (interviews, classification) use MiroFish's own .env settings
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.environ.get("MIROFISH_DIR", os.getcwd()), ".env"))
except ImportError:
    pass


ROSTER_LINE = re.compile(r"^(.+?) is a (\d+)-year-old (woman|man) from (.+?), working as an? (.+?)\. Shopper type: (.+?)\.", re.M)


def read_roster(seed):
    """Shopper roster lines in the seed ("NAME is a 31-year-old woman from CITY, working as a JOB. Shopper type: X.")."""
    return {m.group(1): {"age": int(m.group(2)), "gender": "female" if m.group(3) == "woman" else "male",
                         "place": m.group(4), "profession": m.group(5), "segment": m.group(6)}
            for m in ROSTER_LINE.finditer(open(seed, encoding="utf-8").read())}


def roster_name(member, roster):
    """Simulation usernames look like 'lerato_dlamini_123'; map them back to roster names."""
    key = re.sub(r"_\d+$", "", member or "").replace("_", " ").lower()
    return next((n for n in roster if n.lower() == key), None)


def restore_fallbacks(sid, seed, country):
    """When the persona model is rate-limited, MiroFish falls back to a rule-based profile that keeps the
    graph summary but invents a random age, gender, country and job. Put the roster facts back."""
    roster = read_roster(seed)
    path = os.path.join(SIM_DIR, sid, "reddit_profiles.json")
    profiles = json.load(open(path)); fixed = 0
    for pr in profiles:
        r = roster.get(pr.get("name"))
        if r and pr.get("country") != country:
            pr.update(age=r["age"], gender=r["gender"], country=country, profession=r["profession"],
                      interested_topics=["Online shopping", "Festive gifting", r["segment"]]); fixed += 1
    json.dump(profiles, open(path, "w"), ensure_ascii=False, indent=2)
    print(f"  restored roster facts on {fixed} fallback profiles ({len(roster)} roster shoppers)", flush=True)
    return fixed


def build_and_prepare(seed, requirement, name, chunk_size, pid=None, parallel=1, use_llm=True):
    if not pid:  # with --project, reuse a project whose knowledge graph is already built
        print("1 world definition (ontology)", flush=True)
        pid = upload(seed, requirement, name)
        print("2 knowledge graph", flush=True)
        tid = call("POST", "/graph/build", {"project_id": pid, "chunk_size": chunk_size, "chunk_overlap": 50})["task_id"]
        st = wait("graph", lambda: call("GET", f"/graph/task/{tid}"), lambda s: s["status"] in ("completed", "failed"), every=15, limit=5400)
        if st["status"] == "failed":
            raise RuntimeError(f"graph build failed: {st}")
    print("3 shopper profiles", flush=True)
    sid = call("POST", "/simulation/create", {"project_id": pid, "enable_twitter": False, "enable_reddit": True})["simulation_id"]
    call("POST", "/simulation/prepare", {"simulation_id": sid, "use_llm_for_profiles": use_llm,
                                         "parallel_profile_count": parallel})
    st = wait("prepare", lambda: call("GET", f"/simulation/{sid}")["status"], lambda s: s in ("ready", "failed"), every=30, limit=14400)
    if st == "failed":
        raise RuntimeError("prepare failed")
    return pid, sid


def configure(sid, offers, agents_per_hour, rounds):
    cfg_path = os.path.join(SIM_DIR, sid, "simulation_config.json")
    cfg = json.load(open(cfg_path))
    tc = cfg["time_config"]
    tc["agents_per_hour_max"] = agents_per_hour
    tc["agents_per_hour_min"] = max(1, agents_per_hour // 2)
    # The simulated clock starts at 00:00, so a short run would sit entirely in off-peak night hours with
    # almost nobody active. Treat every round of the run as evening prime time instead.
    tc["peak_hours"] = list(range(min(24, rounds)))
    tc["off_peak_hours"], tc["morning_hours"], tc["work_hours"] = [], [], []
    for a in cfg.get("agent_configs", []):
        a["active_hours"] = list(range(24))
    # The brand posts both offers word for word, so every shopper reacts to the same two messages.
    agents = cfg.get("agent_configs", [])
    hint = offers.get("brand_hint", "").lower()
    brand = next((a for a in agents if hint and hint in json.dumps(a, ensure_ascii=False).lower()
                  and str(a.get("entity_type", "")).lower() not in ("person", "shopper", "consumer")), None)
    poster = (brand or agents[0])["agent_id"] if agents else 0
    cfg["event_config"]["initial_posts"] = [{"content": p, "poster_type": "Brand", "poster_agent_id": poster}
                                            for p in offers["posts"]]
    json.dump(cfg, open(cfg_path, "w"), ensure_ascii=False, indent=2)
    print(f"  {len(agents)} agents; offers posted by agent {poster}", flush=True)
    return len(agents)


def run_sim(sid, rounds):
    print("4 simulation", flush=True)
    call("POST", "/simulation/start", {"simulation_id": sid, "platform": "reddit", "max_rounds": rounds,
                                        "enable_graph_memory_update": False, "force": True})
    log = os.path.join(SIM_DIR, sid, "simulation.log")
    def state():
        if os.path.exists(log) and "模拟循环完成" in open(log, errors="ignore").read():
            return "finished"
        rs = call("GET", f"/simulation/{sid}/run-status")
        return "failed" if rs.get("runner_status") in ("failed", "stopped") else "running"
    st = wait("simulation", state, lambda s: s in ("finished", "failed"), every=30, limit=7200)
    if st == "failed":
        raise RuntimeError("simulation failed or was stopped; see simulation.log")


def collect(sid):
    import sqlite3
    db = sqlite3.connect(os.path.join(SIM_DIR, sid, "reddit_simulation.db")); db.row_factory = sqlite3.Row
    users = {r["user_id"]: r["name"] for r in db.execute("select user_id, name from user")}
    agents = {r["agent_id"]: r["name"] for r in db.execute("select agent_id, name from user")}
    posts = [{"id": r["post_id"], "by": users.get(r["user_id"]), "text": r["content"], "likes": r["num_likes"]}
             for r in db.execute("select * from post")]
    comments = [{"post": r["post_id"], "by": users.get(r["user_id"]), "text": r["content"]} for r in db.execute("select * from comment")]
    return agents, posts, comments


FIELDS = ("CHOICE", "LIKELIHOOD_A", "LIKELIHOOD_B", "BIGGEST_HESITATION", "WHY", "HEADLINE")


def parse(answer):
    out = {}
    for f in FIELDS:
        m = re.search(rf"{f}\**\s*[:：]\s*(.+)", answer or "", re.I)
        out[f.lower()] = m.group(1).strip().strip("*").strip() if m else None
    c = (out["choice"] or "").upper()
    out["choice"] = "A" if re.match(r"^(OFFER\s*)?A\b", c) else "B" if re.match(r"^(OFFER\s*)?B\b", c) else "NEITHER" if c else None
    for k in ("likelihood_a", "likelihood_b"):
        m = re.search(r"\d+(\.\d+)?", out[k] or "")
        out[k] = min(10.0, float(m.group())) if m else None
    return out


def interview_all(sid, agents, question, out_dir, pause, skip_ids=()):
    path = os.path.join(out_dir, "interviews.json")
    done = json.load(open(path)) if os.path.exists(path) else []
    have = {d["agent_id"] for d in done if d.get("answer")}
    print(f"5 interviews ({len(have)} already done)", flush=True)
    for aid, name in agents.items():
        if aid in have or aid in skip_ids:
            continue
        answer = None
        for attempt in range(4):
            try:
                r = call("POST", "/simulation/interview", {"simulation_id": sid, "agent_id": aid, "prompt": question,
                                                           "platform": "reddit", "timeout": 180}, timeout=240)
                res = r.get("result") or r
                answer = res.get("response") or ((res.get("platforms") or {}).get("reddit") or {}).get("response")
                if answer:
                    break
            except Exception as e:  # usually a 429 from the model provider
                print(f"  {name}: retry {attempt + 1} ({str(e)[:80]})", flush=True)
                time.sleep(30 * (attempt + 1))
        rec = {"agent_id": aid, "member": name, "answer": answer, **parse(answer)}
        done = [d for d in done if d["agent_id"] != aid] + [rec]
        json.dump(done, open(path, "w"), ensure_ascii=False, indent=2)
        print(f"  {len(done)}/{len(agents)} {name}: {rec.get('choice')}", flush=True)
        time.sleep(pause)
    return done


def forum_digest(posts, comments, limit=1800):
    lines = []
    for p in posts:
        lines.append(f"POST by {p['by']}: {p['text']}")
        for c in [c for c in comments if c["post"] == p["id"]][:6]:
            lines.append(f"  reply by {c['by']}: {c['text']}")
    text = "\n".join(lines)
    return text if len(text) <= limit else text[:limit] + " ..."


def interview_direct(sid, agents, question, out_dir, model, digest, pause, skip_ids=(), country="South Africa"):
    """Cheaper interviews for tight token budgets: each MiroFish persona answers in character, with the
    forum discussion as shared context, in one compact call (about 1k tokens instead of ~2k+ through the
    simulation environment, which replays the agent's full prompt and memory)."""
    profiles = {i: p for i, p in enumerate(json.load(open(os.path.join(SIM_DIR, sid, "reddit_profiles.json"))))}
    client = OpenAI(base_url=os.environ.get("LLM_BASE_URL"), api_key=os.environ.get("LLM_API_KEY") or "x")
    extra = {"reasoning_effort": "low"} if "gpt-oss" in model else {}
    path = os.path.join(out_dir, "interviews.json")
    done = json.load(open(path)) if os.path.exists(path) else []
    have = {d["agent_id"] for d in done if d.get("answer")}
    todo = [(aid, n) for aid, n in agents.items() if aid not in have and aid not in skip_ids]
    print(f"5 interviews, direct mode on {model} ({len(have)} done, {len(todo)} to go)", flush=True)
    for aid, name in todo:
        pr = profiles.get(aid, {})
        persona = (f"You are {name}, {pr.get('age')}, {pr.get('gender')}, {pr.get('profession')}, living in {pr.get('country')}. "
                   f"{str(pr.get('persona', ''))[:900]}")
        msgs = [{"role": "system", "content": persona + "\nStay fully in character. Be honest about money, trust and doubts; you are free to say no."},
                {"role": "user", "content": f"Earlier today on a {country} shopping forum you saw this discussion:\n{digest}\n\n{question}"}]
        answer = None
        for attempt in range(6):
            try:
                r = client.chat.completions.create(model=model, messages=msgs, max_tokens=700, temperature=0.8, **extra)
                answer = r.choices[0].message.content
                if answer:
                    break
            except Exception as e:
                wait_s = 30 if "per day" not in str(e) else 0
                print(f"  {name}: retry {attempt + 1} ({str(e)[:90]})", flush=True)
                if not wait_s:
                    raise
                time.sleep(wait_s)
        rec = {"agent_id": aid, "member": name, "answer": answer, **parse(answer)}
        done = [d for d in done if d["agent_id"] != aid] + [rec]
        json.dump(done, open(path, "w"), ensure_ascii=False, indent=2)
        print(f"  {len(done)} {name}: {rec.get('choice')}", flush=True)
        time.sleep(pause)
    return done


def classify(records, categories, model):
    """One small LLM call per 25 answers maps each free-text hesitation to a fixed category."""
    client = OpenAI(base_url=os.environ.get("LLM_BASE_URL"), api_key=os.environ.get("LLM_API_KEY") or "x")
    todo = [r for r in records if r.get("biggest_hesitation")]
    for i in range(0, len(todo), 25):
        batch = todo[i:i + 25]
        items = "\n".join(f"{j}. {r['biggest_hesitation']}" for j, r in enumerate(batch))
        msg = (f"Categories: {json.dumps(categories)}\nMap each numbered shopper hesitation to exactly one category. "
               f'Return JSON {{"labels": ["category for 0", "category for 1", ...]}} with {len(batch)} labels.\n\n{items}')
        for attempt in range(4):
            try:
                r = client.chat.completions.create(model=model, messages=[{"role": "user", "content": msg}],
                                                   response_format={"type": "json_object"}, max_tokens=2000)
                labels = json.loads(r.choices[0].message.content)["labels"]
                for rec, lab in zip(batch, labels):
                    rec["objection_category"] = lab if lab in categories else "Other"
                break
            except Exception as e:
                print(f"  classify retry {attempt + 1}: {str(e)[:80]}", flush=True)
                time.sleep(20)
    return records


def tally(records, roster=None):
    ok = [r for r in records if r.get("choice")]
    n = len(ok)
    pct = lambda c: round(100 * c / n, 1) if n else 0.0
    choice = collections.Counter(r["choice"] for r in ok)
    objs = collections.Counter(r.get("objection_category", "Other") for r in ok if r.get("biggest_hesitation"))
    mean = lambda k: round(sum(r[k] for r in ok if r.get(k) is not None) / max(1, sum(1 for r in ok if r.get(k) is not None)), 2)
    return {"panel_size": len(records), "valid_answers": n,
            "choice_pct": {k: pct(choice.get(k, 0)) for k in ("A", "B", "NEITHER")},
            "choice_counts": dict(choice),
            "mean_likelihood": {"A": mean("likelihood_a"), "B": mean("likelihood_b")},
            "objection_pct": {k: pct(v) for k, v in objs.most_common()},
            "objection_counts": dict(objs.most_common()),
            "buyers_of_A_objections": dict(collections.Counter(r.get("objection_category", "Other") for r in ok if r["choice"] == "A").most_common()),
            "choice_by_segment": {seg: dict(collections.Counter(r["choice"] for r in ok if r.get("segment") == seg))
                                  for seg in sorted({r.get("segment") for r in ok if r.get("segment")})}}


def close_env(sid):
    """The simulation keeps its environment open for interviews, and MiroFish refuses to write a report
    while it is open. Close it once interviews are done."""
    try:
        call("POST", "/simulation/close-env", {"simulation_id": sid})
        wait("close", lambda: call("GET", f"/simulation/{sid}/run-status").get("runner_status"),
             lambda s: s not in ("running", "starting"), every=5, limit=120)
    except Exception as e:  # already closed
        print(f"  close-env: {str(e)[:80]}", flush=True)


def report(sid, out_dir):
    print("6 ReportAgent", flush=True)
    close_env(sid)
    r = call("POST", "/report/generate", {"simulation_id": sid, "force_regenerate": True})
    tid, rid = r.get("task_id"), r.get("report_id")
    # Poll by task id only: passing the simulation id makes MiroFish answer with an older report's status.
    st = wait("report", lambda: call("POST", "/report/generate/status", {"task_id": tid}),
              lambda s: s.get("status") in ("completed", "failed"), every=30, limit=7200)
    if st.get("status") == "failed":
        raise RuntimeError(f"ReportAgent failed: {str(st.get('error') or st.get('message'))[:300]}")
    rep_ = call("GET", f"/report/{rid}")
    md = rep_.get("markdown_content") or ""
    if not md:
        raise RuntimeError(f"report {rid} has no content (status {rep_.get('status')})")
    open(os.path.join(out_dir, "report.md"), "w").write(md)
    print(f"  report {rid} saved ({len(md)} chars)", flush=True)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("seed"); a.add_argument("out"); a.add_argument("--offers", required=True)
    a.add_argument("--rounds", type=int, default=3); a.add_argument("--agents-per-hour", type=int, default=12)
    a.add_argument("--chunk-size", type=int, default=900); a.add_argument("--interview-pause", type=int, default=8)
    a.add_argument("--rule-profiles", action="store_true",
                   help="build profiles from the roster text without a model. Test/debug only: on 8 Dec these two-line profiles made 99 of 100 shoppers name card worries (the last detail in each profile), so do not use them for client audits")
    a.add_argument("--profile-parallel", type=int, default=1, help="personas generated at once (1 avoids per-minute rate limits)")
    a.add_argument("--country", default="South Africa", help="country of the shopper panel")
    a.add_argument("--classify-model", default="openai/gpt-oss-20b")
    a.add_argument("--sim"); a.add_argument("--project", help="reuse a project whose graph is built"); a.add_argument("--stop-after-prepare", action="store_true"); a.add_argument("--skip-sim", action="store_true")
    a.add_argument("--skip-report", action="store_true")
    a.add_argument("--interview-model", help="interview personas directly on this model (cheaper) instead of through the simulation")
    a.add_argument("--roster-only", action="store_true", help="interview only the shoppers in the seed's roster")
    a.add_argument("--interview-types", help="comma-separated entity types to interview, e.g. Consumer (default: everyone)")
    o = a.parse_args()
    os.makedirs(o.out, exist_ok=True)
    offers = json.load(open(o.offers))
    sid, pid = o.sim, None
    if not sid:
        pid, sid = build_and_prepare(o.seed, offers["requirement"], os.path.basename(os.path.abspath(o.out)), o.chunk_size, o.project,
                                     o.profile_parallel, not o.rule_profiles)
        restore_fallbacks(sid, o.seed, o.country)
        print(f"PREPARED simulation_id={sid} project_id={pid}", flush=True)
        if o.stop_after_prepare:
            return
    if not o.skip_sim:
        configure(sid, offers, o.agents_per_hour, o.rounds)
        run_sim(sid, o.rounds)
    agents, posts, comments = collect(sid)
    json.dump({"simulation_id": sid, "project_id": pid, "posts": posts, "comments": comments},
              open(os.path.join(o.out, "results.json"), "w"), ensure_ascii=False, indent=2)
    cfg = json.load(open(os.path.join(SIM_DIR, sid, "simulation_config.json")))
    brand_ids = {p["poster_agent_id"] for p in cfg["event_config"].get("initial_posts", [])}
    # Interview only the shopper panel (e.g. --interview-types Consumer); brand, retailer and courier accounts are context.
    types = {a["agent_id"]: str(a.get("entity_type", "")) for a in cfg.get("agent_configs", [])}
    keep = {t.lower() for t in o.interview_types.split(",")} if o.interview_types else None
    skip = brand_ids | ({aid for aid, t in types.items() if t.lower() not in keep} if keep else set())
    if o.roster_only:  # interview exactly the shoppers listed in the seed, whatever type the graph gave them
        roster = read_roster(o.seed)
        skip = brand_ids | {aid for aid, name in agents.items() if not roster_name(name, roster)}
    print(f"  interviewing {len(agents) - len(skip & set(agents))} of {len(agents)} agents", flush=True)
    if o.interview_model:
        recs = interview_direct(sid, agents, offers["question"], o.out, o.interview_model, forum_digest(posts, comments),
                                o.interview_pause, skip_ids=skip, country=o.country)
    else:
        recs = interview_all(sid, agents, offers["question"], o.out, o.interview_pause, skip_ids=skip)
    recs = [r for r in recs if r["agent_id"] not in skip]
    roster = read_roster(o.seed)
    for r in recs:
        rn = roster_name(r["member"], roster)
        r["segment"] = roster[rn]["segment"] if rn else None
    recs = classify(recs, offers["objection_categories"], o.classify_model)
    json.dump(recs, open(os.path.join(o.out, "interviews.json"), "w"), ensure_ascii=False, indent=2)
    t = tally(recs, roster)
    json.dump(t, open(os.path.join(o.out, "tally.json"), "w"), ensure_ascii=False, indent=2)
    print(json.dumps(t, indent=2), flush=True)
    if o.skip_report:
        close_env(sid)
    else:
        report(sid, o.out)
    print("DONE", flush=True)


if __name__ == "__main__":
    sys.exit(main())

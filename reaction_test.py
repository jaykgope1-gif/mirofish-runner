"""One-step MiroFish "Reaction Test" runner for TenderFind SA.

Usage (run from the MiroFish folder, or set MIROFISH_DIR; backend running on :5001):
  backend/.venv/bin/python reaction_test.py SEED_FILE "SIMULATION REQUIREMENT" OUT_DIR [--rounds 10] [--agents-per-hour 4]
       [--question "Interview question for every member"]

Runs: world definition -> knowledge graph -> forum simulation (English, rate-limit friendly)
-> collects posts and comments -> interviews every simulated member -> writes OUT_DIR/results.json and results.md.
"""
import argparse, json, mimetypes, os, sqlite3, sys, time, urllib.request, uuid

API = "http://localhost:5001/api"
HEAD = {"Accept-Language": "en"}  # without this MiroFish answers in Chinese
# Run from the MiroFish folder (or set MIROFISH_DIR) so we can read the simulation files.
SIM_DIR = os.path.join(os.environ.get("MIROFISH_DIR", os.getcwd()), "backend", "uploads", "simulations")


def call(method, path, body=None, timeout=600):
    data, headers = None, dict(HEAD)
    if body is not None:
        data = json.dumps(body).encode(); headers["Content-Type"] = "application/json"
    req = urllib.request.Request(API + path, data=data, method=method, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        out = json.load(r)
    if not out.get("success", True):
        raise RuntimeError(f"{path}: {out.get('error')}")
    return out.get("data", out)


def upload(seed, requirement, name):
    boundary = uuid.uuid4().hex
    parts = []
    for k, v in (("simulation_requirement", requirement), ("project_name", name)):
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    ctype = mimetypes.guess_type(seed)[0] or "text/markdown"
    parts.append((f'--{boundary}\r\nContent-Disposition: form-data; name="files"; filename="{os.path.basename(seed)}"\r\n'
                  f"Content-Type: {ctype}\r\n\r\n").encode() + open(seed, "rb").read() + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    req = urllib.request.Request(API + "/graph/ontology/generate", data=b"".join(parts), method="POST",
                                 headers={**HEAD, "Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req, timeout=600) as r:
        out = json.load(r)
    if not out.get("success"):
        raise RuntimeError(out.get("error"))
    return out["data"]["project_id"]


def wait(label, fn, done, every=8, limit=1800):
    start = time.time()
    while time.time() - start < limit:
        st = fn()
        print(f"  {label}: {st}", flush=True)
        if done(st):
            return st
        time.sleep(every)
    raise TimeoutError(label)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("seed"); a.add_argument("requirement"); a.add_argument("out")
    a.add_argument("--rounds", type=int, default=10)
    a.add_argument("--agents-per-hour", type=int, default=4)
    a.add_argument("--interview-pause", type=int, default=20, help="seconds between interviews (free-tier rate limits)")
    a.add_argument("--resume", metavar="SIMULATION_ID", help="skip steps 1-4 and collect/interview an existing simulation")
    a.add_argument("--question", default="Answer in English, 3-5 short sentences, as yourself: what is your honest reaction, "
                   "what would make you trust or act on this, and what would stop you?")
    o = a.parse_args()
    os.makedirs(o.out, exist_ok=True)

    pid = None
    sid = o.resume
    if not o.resume:
        print("1/6 world definition", flush=True)
        pid = upload(o.seed, o.requirement, os.path.basename(o.out))
        print("2/6 knowledge graph", flush=True)
        tid = call("POST", "/graph/build", {"project_id": pid})["task_id"]
        wait("graph", lambda: call("GET", f"/graph/task/{tid}")["status"], lambda s: s in ("completed", "failed"))
        print("3/6 simulated members", flush=True)
        sid = call("POST", "/simulation/create", {"project_id": pid, "enable_twitter": False, "enable_reddit": True})["simulation_id"]
        call("POST", "/simulation/prepare", {"simulation_id": sid, "use_llm_for_profiles": True, "parallel_profile_count": 2})
        wait("prepare", lambda: call("GET", f"/simulation/{sid}")["status"], lambda s: s in ("ready", "failed"), every=15)

        cfg_path = os.path.join(SIM_DIR, sid, "simulation_config.json")
        cfg = json.load(open(cfg_path))
        cfg["time_config"]["agents_per_hour_max"] = o.agents_per_hour
        cfg["time_config"]["agents_per_hour_min"] = max(1, o.agents_per_hour // 2)
        json.dump(cfg, open(cfg_path, "w"), ensure_ascii=False, indent=2)

        print("4/6 simulation", flush=True)
        call("POST", "/simulation/start", {"simulation_id": sid, "platform": "reddit", "max_rounds": o.rounds,
                                            "enable_graph_memory_update": False, "force": True})
        log = os.path.join(SIM_DIR, sid, "simulation.log")
        wait("simulation", lambda: ("finished" if os.path.exists(log) and "模拟循环完成" in open(log, errors="ignore").read() else "running"),
             lambda s: s == "finished", every=20, limit=3600)

    print("5/6 collecting posts", flush=True)
    db = sqlite3.connect(os.path.join(SIM_DIR, sid, "reddit_simulation.db")); db.row_factory = sqlite3.Row
    users = {r["user_id"]: r["name"] for r in db.execute("select user_id, name from user")}
    agents = {r["agent_id"]: r["name"] for r in db.execute("select agent_id, name from user")}
    posts = [{"id": r["post_id"], "by": users.get(r["user_id"]), "text": r["content"], "likes": r["num_likes"]}
             for r in db.execute("select * from post")]
    comments = [{"post": r["post_id"], "by": users.get(r["user_id"]), "text": r["content"]}
                for r in db.execute("select * from comment")]

    save(o.out, sid, pid, posts, comments, [])  # keep the posts even if interviews fail

    print("6/6 interviews (one member at a time, to stay under free-tier rate limits)", flush=True)
    interviews = []
    for aid, name in agents.items():
        answer = None
        for attempt in range(3):
            try:
                r = call("POST", "/simulation/interview", {"simulation_id": sid, "agent_id": aid, "prompt": o.question,
                                                           "platform": "reddit", "timeout": 180}, timeout=240)
                res = r.get("result") or r
                answer = res.get("response") or ((res.get("platforms") or {}).get("reddit") or {}).get("response")
                break
            except Exception as e:  # usually a 429 from the model provider
                print(f"  {name}: retry {attempt + 1} ({str(e)[:80]})", flush=True)
                time.sleep(30)
        print(f"  interviewed {name}: {'ok' if answer else 'no answer'}", flush=True)
        interviews.append({"member": name, "answer": answer})
        time.sleep(o.interview_pause)
    save(o.out, sid, pid, posts, comments, interviews)


def save(out_dir, sid, pid, posts, comments, interviews):
    o = argparse.Namespace(out=out_dir)
    out = {"simulation_id": sid, "project_id": pid, "posts": posts, "comments": comments, "interviews": interviews}
    json.dump(out, open(os.path.join(o.out, "results.json"), "w"), ensure_ascii=False, indent=2)
    with open(os.path.join(o.out, "results.md"), "w") as f:
        f.write("# Posts\n\n" + "\n\n".join(f"**{p['by']}**: {p['text']}" for p in posts))
        f.write("\n\n# Comments\n\n" + "\n\n".join(f"**{c['by']}** (on post {c['post']}): {c['text']}" for c in comments))
        f.write("\n\n# Interviews\n\n" + "\n\n".join(f"**{i['member']}**: {i['answer']}" for i in interviews))
    print(f"DONE {o.out}/results.md  ({len(posts)} posts, {len(comments)} comments, {len(interviews)} interviews)")


if __name__ == "__main__":
    sys.exit(main())

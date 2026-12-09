"""Apply the local fixes a fresh MiroFish install needs for TenderFind Reaction Tests.

Usage (after MiroFish's own setup has run):
  MIROFISH_DIR/backend/.venv/bin/python apply_fixes.py MIROFISH_DIR

Fixes (safe to run more than once):
1. Groq rejects tool schemas whose "parameters" have no "properties" (OASIS's no-argument "trend"
   action). Patch camel's OpenAI model so such tools get empty properties and no "required" list.
2. MiroFish's persona prompt forces every simulated person's country to be China. Make it follow
   the context instead (e.g. South Africa).
3. The ontology step sends up to 50,000 characters to the model in one request, which is over the
   8,000 tokens-per-minute cap of Groq's free tier. Let ONTOLOGY_MAX_TEXT_CHARS in .env lower it
   (MiroFish then sends representative excerpts instead of the whole seed).
4. Persona generation treats only a fixed list of types (student, person, ...) as individuals, so a
   "Consumer" or "Shopper" entity was written up as an institution. Add shopper-style types to the
   individual list, and back off long enough on rate-limit errors (15s, 30s, 45s instead of 1-3s) for
   Groq's per-minute token window to reset, instead of falling back to a generic rule-based persona.
   The persona prompt is written in Chinese and models often answer in Chinese despite a one-line
   "Please respond in English"; for non-Chinese locales, insist that every value is in that language.
5. The simulation fires up to 30 model calls at once and camel retries a rate-limited call only 3 times,
   1-2 seconds apart, so on a free tier most agents' actions are silently dropped. Read the concurrency
   (SIM_LLM_CONCURRENCY) and camel's retry count/delay (CAMEL_RETRY_ATTEMPTS, CAMEL_RETRY_DELAY) from .env.
6. The ReportAgent pastes whole graph-search results (hundreds of facts) and up to 4,000 characters of
   each earlier section into one request, which a free tier rejects as too large. Cap both from .env
   (REPORT_TOOL_RESULT_MAX_CHARS, REPORT_PREV_SECTION_MAX_CHARS). Its replies ask for up to 4,096 output
   tokens, over some free tiers' output-tokens-per-minute cap; REPORT_MAX_TOKENS lowers that.
7. One model for everything burns a single model's daily token quota. Let the simulation and the
   ReportAgent use their own models (SIM_LLM_MODEL_NAME, REPORT_LLM_MODEL_NAME; both fall back to
   LLM_MODEL_NAME), so profiles, forum rounds and the report can each run on a different model.
8. MiroFish's prompt templates are written in Chinese and models often answer in Chinese despite a
   one-line "Please respond in English". For non-Chinese locales, make the language instruction say
   that every heading, sentence and JSON value must be in that language.
9. 124 personas need about 370k tokens, but a free-tier model allows 200k a day, so on 9 Dec 54 of 124
   profiles fell back to the two-line rule-based profile. When the persona model reports its daily
   (tokens per day) limit, move persona writing to the next model in PROFILE_FALLBACK_MODELS (.env,
   comma-separated, e.g. openai/gpt-oss-safeguard-20b) before falling back to rules.
"""
import glob, os, sys

MARK = "# Local patch: Groq requires"
TOOL_FIX = (
    '            # Local patch: Groq requires "properties" whenever "required" is present.\n'
    '            for _t in tools:\n'
    '                _p = (_t.get("function") or {}).get("parameters")\n'
    '                if isinstance(_p, dict) and not _p.get("properties"):\n'
    '                    _p["properties"] = {}\n'
    '                    _p.pop("required", None)\n'
)


def fix_camel(root):
    paths = glob.glob(os.path.join(root, "backend", ".venv", "lib", "python3*", "site-packages", "camel", "models", "openai_model.py"))
    if not paths:
        return "camel openai_model.py not found (run MiroFish setup first)"
    p = paths[0]
    s = open(p).read()
    if MARK in s:
        return "camel: already patched"
    n = 0
    for old in ('        if tools:\n            request_config["tools"] = tools\n',
                '        if tools is not None:\n            request_config["tools"] = tools\n'):
        head = old.split("\n")[0] + "\n"
        n += s.count(old)
        s = s.replace(old, head + TOOL_FIX + '            request_config["tools"] = tools\n')
    open(p, "w").write(s)
    return f"camel: patched {n} request paths"


def fix_country(root):
    p = os.path.join(root, "backend", "app", "services", "oasis_profile_generator.py")
    s = open(p, encoding="utf-8").read()
    old = '6. country: 国家（使用中文，如"中国"）'
    new = '6. country: 国家（根据上下文填写真实国家，例如 "South Africa"）'
    if old not in s:
        return "persona country: already patched (or prompt changed upstream)"
    n = s.count(old)
    open(p, "w", encoding="utf-8").write(s.replace(old, new))
    return f"persona country: patched {n} prompts"


def fix_ontology_cap(root):
    p = os.path.join(root, "backend", "app", "services", "ontology_generator.py")
    s = open(p, encoding="utf-8").read()
    old = "    MAX_TEXT_LENGTH_FOR_LLM = 50000\n"
    new = '    MAX_TEXT_LENGTH_FOR_LLM = int(os.environ.get("ONTOLOGY_MAX_TEXT_CHARS", "50000"))  # local patch\n'
    if new in s:
        return "ontology: already patched"
    if old not in s:
        return "ontology: limit not found (changed upstream?)"
    s = s.replace(old, new)
    if "\nimport os\n" not in s:
        s = "import os\n" + s
    open(p, "w", encoding="utf-8").write(s)
    return "ontology: text cap now follows ONTOLOGY_MAX_TEXT_CHARS"


def fix_personas(root):
    p = os.path.join(root, "backend", "app", "services", "oasis_profile_generator.py")
    s = open(p, encoding="utf-8").read()
    msgs = []
    old = '"expert", "faculty", "official", "journalist", "activist"\n'
    new = ('"expert", "faculty", "official", "journalist", "activist",\n'
           '        # local patch: shopper-style types are people too\n'
           '        "consumer", "shopper", "customer", "buyer", "influencer", "creator", "brandmanager", "employee"\n')
    if "local patch: shopper-style types" in s:
        msgs.append("individual types already patched")
    elif old in s:
        s = s.replace(old, new); msgs.append("individual types extended")
    else:
        msgs.append("individual type list not found (changed upstream?)")
    old_sleep = "time.sleep(1 * (attempt + 1))  # 指数退避"
    if old_sleep in s:
        s = s.replace(old_sleep, "time.sleep(15 * (attempt + 1))  # local patch: wait out per-minute rate limits")
        msgs.append("retry backoff lengthened")
    else:
        msgs.append("retry backoff already patched or changed")
    old_sys = '        return f"{base_prompt}\\n\\n{get_language_instruction()}"\n'
    new_sys = ('        # local patch: the prompt is Chinese, so spell out the output language for other locales\n'
               '        extra = "" if get_locale() == "zh" else ("\\nIMPORTANT: write every JSON string value (bio, persona, profession, "\n'
               '                 "interested_topics) in the language above only. Do not write any Chinese.")\n'
               '        return f"{base_prompt}\\n\\n{get_language_instruction()}{extra}"\n')
    if "local patch: the prompt is Chinese" in s:
        msgs.append("output language already patched")
    elif old_sys in s:
        s = s.replace(old_sys, new_sys); msgs.append("output language enforced")
    else:
        msgs.append("system prompt not found (changed upstream?)")
    open(p, "w", encoding="utf-8").write(s)
    return "personas: " + ", ".join(msgs)


def fix_sim_throttle(root):
    msgs = []
    for name in ("run_reddit_simulation.py", "run_twitter_simulation.py", "run_parallel_simulation.py"):
        p = os.path.join(root, "backend", "scripts", name)
        if not os.path.exists(p):
            continue
        s = open(p, encoding="utf-8").read()
        n = s.count("semaphore=30,")
        s = s.replace("semaphore=30,", 'semaphore=int(os.environ.get("SIM_LLM_CONCURRENCY", "30")),')
        open(p, "w", encoding="utf-8").write(s)
        msgs.append(f"{name}: {n}")
    paths = glob.glob(os.path.join(root, "backend", ".venv", "lib", "python3*", "site-packages", "camel", "agents", "chat_agent.py"))
    if paths:
        p = paths[0]; s = open(p).read()
        if "CAMEL_RETRY_ATTEMPTS" in s:
            msgs.append("camel retries already patched")
        else:
            s = s.replace("        retry_attempts: int = 3,\n", '        retry_attempts: int = int(os.environ.get("CAMEL_RETRY_ATTEMPTS", "3")),\n', 1)
            s = s.replace("        retry_delay: float = 1.0,\n", '        retry_delay: float = float(os.environ.get("CAMEL_RETRY_DELAY", "1.0")),\n', 1)
            if "\nimport os\n" not in s:
                s = "import os\n" + s
            open(p, "w").write(s)
            msgs.append("camel retries now follow .env")
    return "simulation throttle: " + ", ".join(msgs)


def fix_report_context(root):
    p = os.path.join(root, "backend", "app", "services", "report_agent.py")
    s = open(p, encoding="utf-8").read()
    n = s.count("max_tokens=4096")
    if n:
        s = s.replace("max_tokens=4096", 'max_tokens=int(os.environ.get("REPORT_MAX_TOKENS", "4096"))')
        if "\nimport os\n" not in s:
            s = "import os\n" + s
        open(p, "w", encoding="utf-8").write(s)
    if "REPORT_TOOL_RESULT_MAX_CHARS" in s:
        return f"report context: already patched (report max_tokens made configurable in {n} calls)"
    old_call = ("                result = self._execute_tool(\n"
                "                    call[\"name\"],\n"
                "                    call.get(\"parameters\", {}),\n"
                "                    report_context=report_context\n"
                "                )\n")
    new_call = old_call + ("                # local patch: keep each tool result small enough for low per-request token caps\n"
                           "                _cap = int(os.environ.get(\"REPORT_TOOL_RESULT_MAX_CHARS\", \"0\") or 0)\n"
                           "                if _cap and isinstance(result, str) and len(result) > _cap:\n"
                           "                    result = result[:_cap] + \"\\n...(truncated)\"\n")
    old_prev = '                truncated = sec[:4000] + "..." if len(sec) > 4000 else sec\n'
    new_prev = ('                _pcap = int(os.environ.get("REPORT_PREV_SECTION_MAX_CHARS", "4000"))  # local patch\n'
                '                truncated = sec[:_pcap] + "..." if len(sec) > _pcap else sec\n')
    if old_call not in s or old_prev not in s:
        return "report context: code not found (changed upstream?)"
    s = s.replace(old_call, new_call, 1).replace(old_prev, new_prev, 1)
    if "\nimport os\n" not in s:
        s = "import os\n" + s
    open(p, "w", encoding="utf-8").write(s)
    return "report context: tool results and earlier sections now capped from .env"


def fix_stage_models(root):
    msgs = []
    old = 'llm_model = os.environ.get("LLM_MODEL_NAME", "")'
    new = 'llm_model = os.environ.get("SIM_LLM_MODEL_NAME") or os.environ.get("LLM_MODEL_NAME", "")  # local patch'
    for name in ("run_reddit_simulation.py", "run_twitter_simulation.py", "run_parallel_simulation.py"):
        p = os.path.join(root, "backend", "scripts", name)
        if os.path.exists(p):
            s = open(p, encoding="utf-8").read()
            n = s.count(old)
            if n:
                open(p, "w", encoding="utf-8").write(s.replace(old, new))
            msgs.append(f"{name}: {n}")
    p = os.path.join(root, "backend", "app", "services", "report_agent.py")
    s = open(p, encoding="utf-8").read()
    old_r = "        self.llm = llm_client or LLMClient()\n"
    new_r = ('        # local patch: the report can run on its own model (REPORT_LLM_MODEL_NAME)\n'
             '        self.llm = llm_client or LLMClient(model=os.environ.get("REPORT_LLM_MODEL_NAME") or None)\n')
    if old_r in s:
        s = s.replace(old_r, new_r)
        if "\nimport os\n" not in s:
            s = "import os\n" + s
        open(p, "w", encoding="utf-8").write(s)
        msgs.append("report model configurable")
    elif "REPORT_LLM_MODEL_NAME" in s:
        msgs.append("report model already patched")
    else:
        msgs.append("report LLM client not found (changed upstream?)")
    return "stage models: " + ", ".join(msgs)



def fix_profile_fallback_models(root):
    p = os.path.join(root, "backend", "app", "services", "oasis_profile_generator.py")
    s = open(p, encoding="utf-8").read()
    if "local patch: daily quota" in s:
        return "profile fallback models: already patched"
    call_old = ("                response = create_chat_completion(\n"
                "                    self.client,\n"
                "                    model=self.model_name,\n")
    call_new = ("                used_model = self.model_name  # local patch: daily quota fallback\n"
                "                response = create_chat_completion(\n"
                "                    self.client,\n"
                "                    model=used_model,\n")
    exc_old = ("                last_error = e\n"
               "                import time\n"
               "                time.sleep(15 * (attempt + 1))  # local patch: wait out per-minute rate limits\n")
    exc_new = ("                last_error = e\n"
               "                # local patch: daily quota used up -> next model in PROFILE_FALLBACK_MODELS\n"
               "                if \"tokens per day\" in str(e) and self._next_profile_model(used_model):\n"
               "                    continue\n"
               "                import time\n"
               "                time.sleep(15 * (attempt + 1))  # local patch: wait out per-minute rate limits\n")
    meth_anchor = "    def _fix_truncated_json(self, content: str) -> str:\n"
    meth = ('    def _next_profile_model(self, failed_model) -> bool:\n'
            '        """local patch: after a daily-quota error, write the remaining personas on the next model\n'
            '        listed in PROFILE_FALLBACK_MODELS. Returns False when no model is left."""\n'
            '        import threading\n'
            '        lock = self.__dict__.setdefault("_profile_model_lock", threading.Lock())\n'
            '        with lock:\n'
            '            if self.model_name != failed_model:\n'
            '                return True  # another thread already switched\n'
            '            if not hasattr(self, "_profile_chain"):\n'
            '                self._profile_chain = [m.strip() for m in os.environ.get("PROFILE_FALLBACK_MODELS", "").split(",")\n'
            '                                       if m.strip() and m.strip() != self.model_name]\n'
            '            if not self._profile_chain:\n'
            '                return False\n'
            '            self.model_name = self._profile_chain.pop(0)\n'
            '            logger.warning(f"{failed_model} daily quota used up; personas now use {self.model_name}")\n'
            '            return True\n\n')
    for old in (call_old, exc_old, meth_anchor):
        if s.count(old) != 1:
            return "profile fallback models: code not found (run fix 4 first, or changed upstream?)"
    s = s.replace(call_old, call_new).replace(exc_old, exc_new).replace(meth_anchor, meth + meth_anchor)
    if "\nimport os\n" not in s:
        s = s.replace("\nimport json\n", "\nimport json\nimport os\n", 1)
    open(p, "w", encoding="utf-8").write(s)
    return "profile fallback models: personas switch model on daily-quota errors"


def fix_language(root):
    p = os.path.join(root, "backend", "app", "utils", "locale.py")
    s = open(p, encoding="utf-8").read()
    if "local patch: insist on the output language" in s:
        return "language: already patched"
    old = "    return lang_config.get('llmInstruction', '请使用中文回答。')\n"
    new = ("    instruction = lang_config.get('llmInstruction', '请使用中文回答。')\n"
           "    # local patch: insist on the output language, because the prompt templates are in Chinese\n"
           "    if locale != 'zh':\n"
           "        instruction += (' Write every heading, sentence and JSON string value in this language only.'\n"
           "                        ' Do not write any Chinese, even though these instructions are in Chinese.')\n"
           "    return instruction\n")
    if old not in s:
        return "language: instruction not found (changed upstream?)"
    open(p, "w", encoding="utf-8").write(s.replace(old, new))
    return "language: non-Chinese runs now insist on that language everywhere"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    root = os.path.abspath(sys.argv[1])
    print(fix_camel(root))
    print(fix_country(root))
    print(fix_ontology_cap(root))
    print(fix_personas(root))
    print(fix_sim_throttle(root))
    print(fix_report_context(root))
    print(fix_stage_models(root))
    print(fix_language(root))
    print(fix_profile_fallback_models(root))

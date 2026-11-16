"""Apply the local fixes a fresh MiroFish install needs for TenderFind Reaction Tests.

Usage (after MiroFish's own setup has run):
  MIROFISH_DIR/backend/.venv/bin/python apply_fixes.py MIROFISH_DIR

Fixes (safe to run more than once):
1. Groq rejects tool schemas whose "parameters" have no "properties" (OASIS's no-argument "trend"
   action). Patch camel's OpenAI model so such tools get empty properties and no "required" list.
2. MiroFish's persona prompt forces every simulated person's country to be China. Make it follow
   the context instead (e.g. South Africa).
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
        return "personas: already patched (or prompt changed upstream)"
    n = s.count(old)
    open(p, "w", encoding="utf-8").write(s.replace(old, new))
    return f"personas: patched {n} prompts"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    root = os.path.abspath(sys.argv[1])
    print(fix_camel(root))
    print(fix_country(root))

"""Step 3b: independent AI judging (Claude opus + Codex), one fresh session per image.
Usage: judge.py [limit]  (resumable; limit = first N images only)"""
import json, os, re, shutil, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor

RUNS = "/mnt/HDD10TB-2/aburatani/2025_03_aburatani_sam2/runs/2026-11-21-old-pointer-probe"
J = "/tmp/old-pointer-probe-judge"
CX = os.path.expanduser("~/.local/share/codex-stable/current/bin/linux-x86_64/codex")
SCHEMA = json.dumps({"type": "object", "properties": {
    "label": {"type": "string", "enum": ["positive", "negative", "undeterminable"]},
    "offscreen": {"type": "boolean"}, "gt_missing_seen": {"type": "boolean"}, "reason": {"type": "string"}},
    "required": ["label", "offscreen", "gt_missing_seen", "reason"], "additionalProperties": False})
os.makedirs(J, exist_ok=True)
open(f"{J}/schema.json", "w").write(SCHEMA)
PROMPT_INT = """この画像は、ある人物を時間順に切り出したコマを並べたものです。各コマの上の番号は相対フレーム番号で、「-1」は隠れる直前、「t」は再び見えた時点です。色付きの実線の枠が対象の人物です（点線は、その位置を推定した枠です）。
次の基準で判定してください。
- positive：「-1」と「t」で対象の人物が見えていて、その間のすべてのコマで、対象の人物の体の半分以上が他の人や物に隠れているか、画面の外にいる
- negative：「-1」または「t」で対象の人物が見えていない、または、その間のコマのうち1枚でも、対象の人物の体の半分以上が見えている
- undeterminable：対象の人物がどれか特定できない、または画像から判断できない
指定の JSON 形式だけで答えてください。"""
PROMPT_FRM = """この画像の色付きの枠が対象の人物です。対象の人物の体の半分以上が見えているかを判定してください。
- positive：半分以上が見えている
- negative：半分以上が他の人や物に隠れている
- undeterminable：対象の人物がどれか特定できない、または判断できない
指定の JSON 形式だけで答えてください。"""
CLAUDE_CMD = ["claude", "-p", "--model", "opus", "--tools", "Read", "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}',
              "--disable-slash-commands", "--setting-sources", "", "--json-schema", SCHEMA, "--no-session-persistence",
              "--output-format", "json"]


class QuotaError(Exception):
    pass


QUOTA = threading.Event()  # set when the usage limit is hit: no retry, no null file, stop and resume after the reset


def valid(o):
    return isinstance(o, dict) and o.get("label") in ("positive", "negative", "undeterminable") and \
        isinstance(o.get("offscreen"), bool) and isinstance(o.get("gt_missing_seen"), bool) and isinstance(o.get("reason"), str)


def call(judge, name, kind, d):
    prompt = PROMPT_INT if kind == "int" else PROMPT_FRM
    if judge == "claude":
        r = subprocess.run(CLAUDE_CMD + ["画像ファイルはカレントディレクトリの img.png です。Read ツールで開いてから判定してください。\n" + prompt],
                           cwd=d, capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL)
        o = json.loads(r.stdout)
        if o.get("is_error"):
            raise RuntimeError(o.get("result"))
        return o["structured_output"]
    out = f"{d}/out.json"
    if os.path.exists(out):
        os.remove(out)
    r = subprocess.run([CX, "exec", "-m", "gpt-6.2-astra", "-c", 'model_reasoning_effort="high"', "-s", "read-only", "-C", d,
                        "--skip-git-repo-check", "--ephemeral", "--output-schema", f"{J}/schema.json", "-o", out, "-i", f"{d}/img.png", "-"],
                       input=prompt, cwd=d, capture_output=True, text=True, timeout=900)
    txt = r.stdout + r.stderr
    if "usage limit" in txt:
        raise QuotaError(txt)
    return json.loads(open(out).read())


def work(args):
    judge, i, name, kind = args
    of = f"{RUNS}/judge/out/{judge}/{name}.json"
    if os.path.exists(of) or QUOTA.is_set():
        return
    d = f"{J}/{i:04d}"
    os.makedirs(d, exist_ok=True)
    shutil.copy(f"{RUNS}/judge/img/{name}", f"{d}/img.png")
    err = None
    for a in range(3):
        try:
            o = call(judge, name, kind, d)
            if valid(o):
                json.dump(dict(result=o, attempts=a + 1), open(of, "w"))
                return
            err = f"invalid json {o}"
        except QuotaError as e:
            QUOTA.set()
            m = re.search(r"try again at ([^\n.]*?[AP]M)", str(e))
            open(f"{J}/reset_time.txt", "w").write(m.group(1) if m else "")
            return
        except Exception as e:  # network, quota, timeout, json
            err = repr(e)[:300]
        time.sleep(5 * (a + 1))
    json.dump(dict(result=None, error=err, attempts=3), open(of, "w"))


if __name__ == "__main__":
    mp = json.load(open(f"{RUNS}/judge/mapping.json"))
    names = sorted(mp)
    if len(sys.argv) > 1:
        names = names[:int(sys.argv[1])]
    jobs = [(j, int(n[:4]), n, mp[n]["kind"]) for n in names for j in ("claude", "codex")]
    for j in ("claude", "codex"):
        os.makedirs(f"{RUNS}/judge/out/{j}", exist_ok=True)
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(work, jobs))
    print("judge done", len(jobs))
    if QUOTA.is_set():
        print("quota hit")
        sys.exit(3)

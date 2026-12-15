#!/usr/bin/env python3
"""Kaggle 自動運用の見張り（spec: kaggle-name-that-llm/specs/2026-12-15-watchdog-auto-resume-spec.md）。

crontab から15分ごとに起動する。LLM は異常のときだけ起動する。

  python3 -I kaggle_watchdog.py                 # 通常（cron）
  python3 -I kaggle_watchdog.py --dry-run       # 検出だけ。Claude・tmux・通知・状態の保存をしない
  python3 -I kaggle_watchdog.py --no-act        # Claude に判断させるが、tmux には送らない（通知はファイルだけ）
  python3 -I kaggle_watchdog.py --goals-db COPY --tmux-session NAME --state-dir DIR   # 検証用の差し替え

設定: ~/.config/kaggle-watchdog/config（JSON、Git の外）
状態: ~/.local/state/kaggle-watchdog/
"""
from __future__ import annotations

import argparse
import csv
import fcntl
import hashlib
import io
import json
import os
import re
import smtplib
import sqlite3
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone, timedelta
from email.message import EmailMessage
from pathlib import Path

JST = timezone(timedelta(hours=9))
HOME = Path.home()
WORKSPACE = Path("/mnt/HDD10TB-2/aburatani/research-workspace")
PROJECT = WORKSPACE / ".research/lab/projects/kaggle-name-that-llm"
SCRIPTS = WORKSPACE / ".agents/skills/kaggle-workflow/scripts"
GUIDE = WORKSPACE / ".agents/skills/kaggle-workflow/references/watchdog-decision-guide.md"
DECISION_LOG = PROJECT / "experiments/2026-12-15-watchdog-decisions.md"

DEFAULTS = {
    "thread_id": "01a1a7ce-0e28-7540-bdcd-c874159fbae7",
    "tmux_session": "codex-worker",
    "goals_db": str(HOME / ".codex/goals_1.sqlite"),
    "codex_bin": str(HOME / ".local/share/codex-stable/current/bin/linux-x86_64/codex"),
    "claude_bin": str(HOME / ".local/bin/claude"),
    "uv_bin": str(HOME / ".local/bin/uv"),
    "kaggle_dir": "/mnt/HDD10TB-2/aburatani/kaggle",
    "competition": "name-that-llm",
    "git_paths": [
        ".research/lab/projects/kaggle-name-that-llm",
        ".agents/skills/kaggle-workflow",
    ],
    "extra_git_repos": ["/mnt/HDD10TB-2/aburatani/kaggle/name-that-llm"],
    "stall_hours": 3.0,
    "submissions_every_min": 30,
    "wait_recheck_hours": 2.0,
    "max_resumes_per_reason_24h": 2,
    "claude_timeout_min": 20,
    "claude_guard_percent": 15,
    "notify": {"method": "file"},
}


def now() -> datetime:
    return datetime.now(JST)


def ts(d: datetime | None = None) -> str:
    return (d or now()).strftime("%Y-%m-%d %H:%M JST")


def load_config(path: Path) -> dict:
    cfg = json.loads(json.dumps(DEFAULTS))
    if path.exists():
        user = json.loads(path.read_text())
        for k, v in user.items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                cfg[k].update(v)
            else:
                cfg[k] = v
    return cfg


def run(cmd: list[str], timeout: int = 60, cwd: str | None = None, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd, env=env)


# ---------------------------------------------------------------- 状態の取得

def tmux_state(session: str) -> dict:
    r = run(["tmux", "has-session", "-t", session])
    if r.returncode != 0:
        return {"session": False, "codex": False, "busy": False, "pane": ""}
    cur = run(["tmux", "list-panes", "-t", session, "-F", "#{pane_current_command}"]).stdout.strip()
    pid = run(["tmux", "list-panes", "-t", session, "-F", "#{pane_pid}"]).stdout.split()
    if pid:
        kids = run(["ps", "-o", "comm=", "--ppid", pid[0]]).stdout.split()
        cur = " ".join([cur, *kids])
    pane = run(["tmux", "capture-pane", "-p", "-t", session, "-S", "-200"]).stdout
    tail = "\n".join(pane.rstrip().splitlines()[-10:])
    codex = "codex" in cur.lower()  # Codex が終わるとシェル（bash）に戻る
    return {
        "session": True,
        "codex": codex,
        "busy": "esc to interrupt" in tail,
        "current_command": cur,
        "pane": pane,
    }


def goal_state(db: str, thread_id: str) -> dict:
    try:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=10)
        row = con.execute(
            "select status, tokens_used, time_used_seconds, updated_at_ms from thread_goals where thread_id=?",
            (thread_id,),
        ).fetchone()
        con.close()
    except Exception as e:  # noqa: BLE001
        return {"error": f"{type(e).__name__}: {e}"}
    if not row:
        return {"error": "goal row not found"}
    return {"status": row[0], "tokens_used": row[1], "time_used_seconds": row[2], "updated_at_ms": row[3]}


def last_commit_epoch(cfg: dict) -> int:
    best = 0
    r = run(["git", "-C", str(WORKSPACE), "log", "-1", "--format=%ct", "--", *cfg["git_paths"]])
    if r.returncode == 0 and r.stdout.strip():
        best = int(r.stdout.strip())
    for repo in cfg.get("extra_git_repos", []):
        if Path(repo, ".git").exists():
            r = run(["git", "-C", repo, "log", "-1", "--format=%ct"])
            if r.returncode == 0 and r.stdout.strip():
                best = max(best, int(r.stdout.strip()))
    return best


def submissions(cfg: dict) -> list[dict] | None:
    env = dict(os.environ)
    r = run(
        [cfg["uv_bin"], "run", "--env-file", ".env", "kaggle", "competitions", "submissions", cfg["competition"], "--csv"],
        timeout=180, cwd=cfg["kaggle_dir"], env=env,
    )
    if r.returncode != 0:
        return None
    text = r.stdout
    start = text.find("ref,") if "ref," in text else text.find("fileName")
    if start < 0:
        return None
    rows = list(csv.DictReader(io.StringIO(text[start:])))
    return rows[:15]


# ---------------------------------------------------------------- 状態ファイル

class State:
    def __init__(self, d: Path):
        self.dir = d
        self.path = d / "state.json"
        self.data = json.loads(self.path.read_text()) if self.path.exists() else {}

    def save(self) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=1))
        tmp.replace(self.path)


# ---------------------------------------------------------------- 通知・記録

def notify(cfg: dict, state_dir: Path, subject: str, body: str, dry: bool, file_only: bool = False) -> str:
    """通知を送る。必ずファイル（notifications.log）にも残す。返り値は送れた経路。"""
    line = f"## {ts()} {subject}\n\n{body}\n\n"
    if dry:
        print(f"[dry-run notify] {subject}\n{body}\n")
        return "dry-run"
    state_dir.mkdir(parents=True, exist_ok=True)
    with open(state_dir / "notifications.log", "a") as f:
        f.write(line)
    n = cfg.get("notify", {})
    method = "file" if file_only else n.get("method", "file")
    try:
        if method == "smtp":
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = n["from"]
            msg["To"] = n["to"]
            msg.set_content(body)
            pw = Path(os.path.expanduser(n["password_file"])).read_text().strip()
            with smtplib.SMTP(n["host"], int(n.get("port", 587)), timeout=30) as s:
                s.starttls()
                s.login(n["user"], pw)
                s.send_message(msg)
            return "smtp"
        if method == "webhook":
            url = Path(os.path.expanduser(n["url_file"])).read_text().strip()
            key = n.get("text_key", "content")  # Discord: content / Slack: text
            text = f"{subject}\n{body}"[:1900]
            req = urllib.request.Request(url, data=json.dumps({key: text}).encode(), headers={"Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=30).read()
            return "webhook"
    except Exception as e:  # noqa: BLE001
        with open(state_dir / "notifications.log", "a") as f:
            f.write(f"- 通知の送信に失敗: {type(e).__name__}: {e}\n\n")
        return "file(send-failed)"
    return "file"


def log_decision(row: str, dry: bool) -> None:
    global DECISION_LOG
    if dry:
        print(f"[dry-run log] {row}")
        return
    if not DECISION_LOG.exists():
        DECISION_LOG.write_text(
            "---\ndate: 2026-12-15\nproject: kaggle-name-that-llm\ntags: [operations, watchdog]\n---\n\n"
            "# 監視と自動再開の判断ログ\n\n"
            "[spec](../specs/2026-12-15-watchdog-auto-resume-spec.md)。見張り（kaggle_watchdog.py）が異常を見つけたときの判断を1行ずつ書く。\n\n"
            "| 日時 | 検出 | 判断 | 理由 | Codex への指示 |\n|---|---|---|---|---|\n"
        )
    with open(DECISION_LOG, "a") as f:
        f.write(row + "\n")


def cell(s: str, n: int = 300) -> str:
    return re.sub(r"\s+", " ", s or "").replace("|", "／")[:n]


# ---------------------------------------------------------------- tmux 操作

def send_to_codex(session: str, text: str) -> None:
    run(["tmux", "send-keys", "-t", session, "-l", text])
    time.sleep(1)
    run(["tmux", "send-keys", "-t", session, "Enter"])
    time.sleep(3)
    tail = run(["tmux", "capture-pane", "-p", "-t", session]).stdout[-600:]
    if "tab to queue message" in tail:
        run(["tmux", "send-keys", "-t", session, "Tab"])
        time.sleep(1)


def wait_idle(session: str, limit_s: int) -> bool:
    end = time.time() + limit_s
    time.sleep(5)
    while time.time() < end:
        st = tmux_state(session)
        if not st["session"]:
            return False
        if not st["busy"]:
            return True
        time.sleep(15)
    return False


def start_codex(cfg: dict, session: str) -> bool:
    """tmux（とその中の Codex）を作り直す。goal は paused のまま開く（Leave paused）。"""
    st = tmux_state(session)
    if not st["session"]:
        r = run(["tmux", "new-session", "-d", "-s", session, "-c", str(WORKSPACE), "-x", "220", "-y", "50"])
        if r.returncode != 0:
            return False
    cmd = f'{cfg["codex_bin"]} resume {cfg["thread_id"]} --no-daemon -C {WORKSPACE}'
    run(["tmux", "send-keys", "-t", session, cmd, "Enter"])
    for _ in range(40):
        time.sleep(3)
        pane = run(["tmux", "capture-pane", "-p", "-t", session]).stdout
        if "Resume paused goal" in pane or "Leave paused" in pane:
            run(["tmux", "send-keys", "-t", session, "Down"])
            time.sleep(1)
            run(["tmux", "send-keys", "-t", session, "Enter"])
            time.sleep(3)
            return True
        if "Ask Codex" in pane or "Pursuing goal" in pane or "Goal stalled" in pane:
            return True
    return False


# ---------------------------------------------------------------- 判断（Claude）

DECISION_RE = re.compile(r"\{[^{}]*\"decision\"[^{}]*\}", re.S)


def ask_claude(cfg: dict, situation: dict) -> dict:
    guide = GUIDE.read_text()
    prompt = (
        guide
        + "\n\n# 今回の状況（見張りが集めたもの）\n\n```json\n"
        + json.dumps(situation, ensure_ascii=False, indent=1)
        + "\n```\n"
    )
    allowed = [
        "Read", "Grep", "Glob",
        "Bash(git log:*)", "Bash(git show:*)", "Bash(git status:*)",
        "Bash(tmux capture-pane:*)", "Bash(tail:*)", "Bash(ls:*)",
        "Bash(nvidia-smi:*)", "Bash(ssh 141 nvidia-smi:*)",
    ]
    cmd = [cfg["claude_bin"], "-p", prompt, "--output-format", "json", "--allowedTools", *allowed]
    env = dict(os.environ)
    env["PATH"] = f"{HOME}/.local/bin:/usr/local/bin:/usr/bin:/bin"
    try:
        r = run(cmd, timeout=int(cfg["claude_timeout_min"]) * 60, cwd=str(WORKSPACE), env=env)
    except subprocess.TimeoutExpired:
        return {"decision": "escalate", "reason": "判断役の Claude が時間内に終わらなかった", "error": "timeout"}
    text = r.stdout
    try:
        text = json.loads(r.stdout).get("result", r.stdout)
    except Exception:  # noqa: BLE001
        pass
    found = DECISION_RE.findall(text or "")
    if not found:
        return {"decision": "escalate", "reason": "判断役の Claude の出力を読めなかった", "raw": (text or r.stderr)[-1500:]}
    try:
        d = json.loads(found[-1])
    except Exception:  # noqa: BLE001
        # カンマ抜けなどで壊れていても、各項目を個別に拾う
        d = {}
        for k in ("decision", "reason", "message_to_codex", "question_for_user"):
            m = re.search(rf'"{k}"\s*:\s*"((?:[^"\\]|\\.)*)"', found[-1], re.S)
            if m:
                d[k] = json.loads(f'"{m.group(1)}"')
        if "decision" not in d:
            return {"decision": "escalate", "reason": "判断の JSON が壊れていた", "raw": found[-1][:1500]}
    if d.get("decision") not in {"resume", "repair_resume", "wait", "escalate"}:
        d = {"decision": "escalate", "reason": f"不明な判断: {d.get('decision')}", "raw": json.dumps(d, ensure_ascii=False)}
    return d


def claude_guard(cfg: dict) -> tuple[bool, str]:
    r = run(["python3", "-I", str(SCRIPTS / "claude_rate_limit.py"), "--guard", str(cfg["claude_guard_percent"])], timeout=120)
    return r.returncode == 0, (r.stdout + r.stderr).strip()[-300:]


# ---------------------------------------------------------------- 本体

def detect(cfg: dict, args, st: State) -> tuple[list[str], dict]:
    t = tmux_state(args.tmux_session)
    g = goal_state(args.goals_db, cfg["thread_id"])
    nowe = time.time()
    commit = last_commit_epoch(cfg)

    prog = st.data.setdefault("progress", {})
    tokens = g.get("tokens_used")
    if tokens is not None and tokens != prog.get("tokens_used"):
        prog["tokens_used"] = tokens
        prog["tokens_changed_at"] = nowe
    prog.setdefault("tokens_changed_at", nowe)
    last_progress = max(prog.get("tokens_changed_at", 0), commit, (g.get("updated_at_ms") or 0) / 1000)

    issues: list[str] = []
    if "error" in g:
        issues.append("goal:unreadable")
    elif g["status"] != "active":
        issues.append(f"goal:{g['status']}")
    if not t["session"]:
        issues.append("tmux:missing")
    elif not t["codex"]:
        issues.append("codex:not-running")
    if g.get("status") == "active" and t["codex"] and nowe - last_progress > cfg["stall_hours"] * 3600:
        issues.append("stalled")

    situation = {
        "checked_at": ts(),
        "issues": issues,
        "goal": g,
        "tmux": {k: v for k, v in t.items() if k != "pane"},
        "hours_since_progress": round((nowe - last_progress) / 3600, 2),
        "last_kaggle_commit": ts(datetime.fromtimestamp(commit, JST)) if commit else None,
        "codex_pane_tail": "\n".join(t["pane"].rstrip().splitlines()[-120:]),
        "recent_decisions": st.data.get("history", [])[-8:],
    }
    return issues, situation


def check_submissions(cfg: dict, args, st: State) -> None:
    last = st.data.get("subs_checked_at", 0)
    # Cron runs every 15 minutes. Leave one cron-slot of grace below the
    # nominal 30-minute interval so a run a few seconds before the boundary
    # does not defer the next submission check by another 15 minutes.
    interval = cfg["submissions_every_min"] * 60
    cron_grace = 5 * 60
    if not args.force_subs and time.time() - last < interval - cron_grace:
        return
    rows = submissions(cfg)
    if rows is None:
        if not args.dry_run:
            st.data["subs_checked_at"] = time.time()
        return
    known = st.data.get("subs", {})
    first = not known  # 初回は記録するだけで通知しない
    changes = []
    for r in rows:
        ref = r.get("ref") or r.get("fileName")
        key = f"{r.get('status')}|{r.get('publicScore')}"
        if not first and known.get(ref) != key:
            changes.append(r)
        known[ref] = key
    if changes:
        body = "\n".join(
            f"- ref {r.get('ref')} {r.get('status')} Public {r.get('publicScore') or '-'}  {cell(r.get('description',''), 120)}"
            for r in changes
        )
        notify(cfg, args.state_dir, "[kaggle] 提出の状態が変わりました", body, args.dry_run, file_only=args.no_act)
    if not args.dry_run:
        st.data["subs"] = known
        st.data["subs_checked_at"] = time.time()


def resumes_24h(st: State, key: str) -> int:
    lim = time.time() - 86400
    return sum(1 for h in st.data.get("history", []) if h.get("key") == key and h.get("decision") in {"resume", "repair_resume"} and h.get("t", 0) > lim)


def handle(cfg: dict, args, st: State, issues: list[str], situation: dict) -> None:
    key = ",".join(sorted(issues))
    handled = st.data.get("handled", {})
    if not issues:
        if handled.get("key"):
            notify(cfg, args.state_dir, "[kaggle] 正常に戻りました", f"前回の異常: {handled['key']}", args.dry_run, file_only=args.no_act)
        if not args.dry_run:
            st.data["handled"] = {}
        return

    # 同じ異常をすでに扱ったか
    if handled.get("key") == key and not args.force_decide:
        if handled.get("decision") == "escalate":
            return  # ユーザーの判断待ち。状態が変わるまで何もしない
        if handled.get("decision") == "wait" and time.time() - handled.get("t", 0) < cfg["wait_recheck_hours"] * 3600:
            return
        if handled.get("decision") in {"resume", "repair_resume"} and time.time() - handled.get("t", 0) < 30 * 60:
            return  # 再開直後。反映を待つ

    if args.dry_run:
        print(f"[dry-run] 異常を検出: {key}（Claude は起動しない）")
        print(json.dumps({k: v for k, v in situation.items() if k != "codex_pane_tail"}, ensure_ascii=False, indent=1))
        return

    if resumes_24h(st, key) >= cfg["max_resumes_per_reason_24h"]:
        d = {"decision": "escalate", "reason": f"同じ理由（{key}）で24時間に{cfg['max_resumes_per_reason_24h']}回再開したが、また止まった"}
    else:
        ok, guard_msg = claude_guard(cfg)
        if not ok:
            d = {"decision": "escalate", "reason": f"Claude の利用枠の guard を通らず、判断役を起動できなかった（{cell(guard_msg, 150)}）"}
        else:
            d = ask_claude(cfg, situation)

    acted = act(cfg, args, d)
    entry = {"t": time.time(), "at": ts(), "key": key, "decision": d["decision"], "reason": d.get("reason", ""), "acted": acted}
    st.data.setdefault("history", []).append(entry)
    st.data["history"] = st.data["history"][-100:]
    st.data["handled"] = {"key": key, "decision": d["decision"], "t": time.time()}

    tag = " [no-act]" if args.no_act else ""
    log_decision(
        f"| {ts()}{tag} | {cell(key, 80)} | {d['decision']} | {cell(d.get('reason', ''))} | {cell(d.get('message_to_codex', ''), 400)} |",
        False,
    )
    label = {"resume": "再開", "repair_resume": "直して再開", "wait": "待機", "escalate": "要判断"}[d["decision"]]
    body = (
        f"検出: {key}\n判断: {label}\n理由: {d.get('reason', '')}\n"
        + (f"Codex への指示: {d.get('message_to_codex')}\n" if d.get("message_to_codex") else "")
        + (f"ユーザーに確認したいこと: {d.get('question_for_user')}\n" if d.get("question_for_user") else "")
        + f"実行結果: {acted}\n"
        + (f"\n(raw) {d.get('raw')}\n" if d.get("raw") else "")
        + f"\n判断ログ: {DECISION_LOG}"
    )
    notify(cfg, args.state_dir, f"[kaggle] {label}: {cell(d.get('reason', key), 60)}", body, False, file_only=args.no_act)


def act(cfg: dict, args, d: dict) -> str:
    if args.no_act:
        return "no-act（tmux には送っていない）"
    s = args.tmux_session
    dec = d["decision"]
    if dec in {"wait", "escalate"}:
        return "なし"
    if dec == "repair_resume":
        t = tmux_state(s)
        if not t["codex"]:
            if not start_codex(cfg, s):
                return "Codex の起動を確かめられなかった"
    t = tmux_state(s)
    if not t["codex"]:
        return "Codex が動いていないため、指示を送れなかった"
    msg = d.get("message_to_codex") or ""
    if msg:
        if t["busy"]:
            wait_idle(s, 20 * 60)
        send_to_codex(s, "[監視役の Claude より] " + msg)
        wait_idle(s, 30 * 60)
    g = goal_state(args.goals_db, cfg["thread_id"])
    if g.get("status") != "active":
        send_to_codex(s, "/goal resume")
        time.sleep(5)
        g = goal_state(args.goals_db, cfg["thread_id"])
    return f"指示を送信、goal={g.get('status')}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(HOME / ".config/kaggle-watchdog/config"))
    ap.add_argument("--state-dir", default=None)
    ap.add_argument("--goals-db", default=None)
    ap.add_argument("--tmux-session", default=None)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-act", action="store_true")
    ap.add_argument("--force-decide", action="store_true", help="同じ異常を扱い済みでも判断させる（検証用）")
    ap.add_argument("--force-subs", action="store_true", help="提出の確認を間隔に関係なく行う")
    ap.add_argument("--skip-subs", action="store_true")
    ap.add_argument("--decision-log", default=None, help="判断ログの書き先（検証用に差し替える）")
    ap.add_argument("--situation-file", default=None, help="検証用：状況の JSON を読み、検出を飛ばして判断だけさせる（--no-act と併用）")
    ap.add_argument("--test-notify", action="store_true", help="テスト通知を1通送って終わる")
    args = ap.parse_args()

    cfg = load_config(Path(args.config))
    if args.decision_log:
        global DECISION_LOG
        DECISION_LOG = Path(args.decision_log)
    args.state_dir = Path(args.state_dir or HOME / ".local/state/kaggle-watchdog")
    args.goals_db = args.goals_db or cfg["goals_db"]
    args.tmux_session = args.tmux_session or cfg["tmux_session"]

    if args.test_notify:
        via = notify(cfg, args.state_dir, "[kaggle] 監視のテスト通知", f"{ts()} に kaggle_watchdog.py から送ったテストです。", False)
        print(f"sent via {via}")
        return 0

    args.state_dir.mkdir(parents=True, exist_ok=True)
    lock = open(args.state_dir / "lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return 0  # 前回の実行（判断中など）がまだ動いている

    st = State(args.state_dir)
    if args.situation_file:
        if not args.no_act:
            print("--situation-file は --no-act と一緒に使う", file=sys.stderr)
            return 2
        situation = json.loads(Path(args.situation_file).read_text())
        handle(cfg, args, st, situation["issues"], situation)
        st.save()
        print(json.dumps(st.data.get("history", [])[-1], ensure_ascii=False))
        return 0
    try:
        issues, situation = detect(cfg, args, st)
        if not args.skip_subs:
            check_submissions(cfg, args, st)
        handle(cfg, args, st, issues, situation)
        if args.dry_run:
            print(f"issues={issues}")
    except Exception as e:  # noqa: BLE001
        prev = st.data.get("last_error")
        msg = f"{type(e).__name__}: {e}"
        if msg != prev:
            notify(cfg, args.state_dir, "[kaggle] 見張り自体のエラー", msg, args.dry_run)
        st.data["last_error"] = msg
        if not args.dry_run:
            st.save()
        raise
    st.data["last_error"] = None
    st.data["last_run"] = ts()
    if not args.dry_run:
        st.save()
    return 0


if __name__ == "__main__":
    sys.exit(main())

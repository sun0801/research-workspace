"""Run judge.py; on a usage limit, sleep until the reset time and run it again (until all judged)."""
import datetime, re, subprocess, sys, time
J = "/tmp/old-pointer-probe-judge"
while True:
    rc = subprocess.run([sys.executable, "judge.py"]).returncode
    print(datetime.datetime.now(), "judge.py rc", rc, flush=True)
    if rc != 3:
        break
    t = open(f"{J}/reset_time.txt").read().strip()
    now = datetime.datetime.now()
    m = re.search(r"(?:([A-Z][a-z]{2}) (\d+)\w*, (\d{4}) )?(\d+):(\d+) ([AP]M)", t)
    if m:
        h = int(m[4]) % 12 + (12 if m[6] == "PM" else 0)
        due = now.replace(hour=h, minute=int(m[5]), second=0, microsecond=0)
        if m[1]:
            due = due.replace(year=int(m[3]), month=datetime.datetime.strptime(m[1], "%b").month, day=int(m[2]))
        elif due < now:
            due += datetime.timedelta(days=1)
        due += datetime.timedelta(minutes=5)
    else:
        due = now + datetime.timedelta(hours=1)
    print("reset", t, "-> sleep until", due, flush=True)
    time.sleep(max(60, (due - datetime.datetime.now()).total_seconds()))

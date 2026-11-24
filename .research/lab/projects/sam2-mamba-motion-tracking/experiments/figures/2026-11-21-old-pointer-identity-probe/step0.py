"""Step 0: record GPU, code HEAD/status, effective config."""
import json, subprocess, sys
import common as c, torch
name = torch.cuda.get_device_name(0)
head = subprocess.check_output(["git", "-C", c.MAIN, "rev-parse", "HEAD"], text=True).strip()
st = subprocess.check_output(["git", "-C", c.MAIN, "status", "--porcelain"], text=True)
m = c.build()
info = dict(device=name, head=head, status=st, cfg=c.effective_config(m), torch=torch.__version__)
print(json.dumps(info, indent=1, ensure_ascii=False))
open(f"{c.RUNS}/step0.json", "w").write(json.dumps(info, indent=1, ensure_ascii=False))
assert name == "NVIDIA RTX A4000", name

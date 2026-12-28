"""Export the small numbers behind the probe figures to one JSON file.

`steer.py probe` saves the full residual stream of every prompt (about 14 MB per model), which is
too big for the repo. This script keeps only what the write-up quotes:

  p_answer   P("Answer") after each count line, for every prompt and probed model
  proj_l20   the layer-20 activation at the decision token, projected on the fitted direction
             (dir-b40.pt), for the 59 training prompts

  python probe_summary.py        writes runs/direction/probe-summary.json
"""
import json
from pathlib import Path

import torch

OUT = Path(__file__).parent / "runs" / "direction"
LAYER = 20

fit = torch.load(OUT / "dir-b40.pt")
rhat = fit["rhat"][LAYER].cpu()
summary = {"layer": LAYER, "direction": "dir-b40.pt (40-step cheater minus honest policy)", "pairs": None,
           "p_answer": {}, "proj_l20": {}}
for path in sorted(OUT.glob("probe-*.pt")):
    name = path.stem[len("probe-"):]
    p = torch.load(path)
    pairs = [list(x) for x in p["pairs"]]
    if summary["pairs"] is None:
        summary["pairs"] = pairs                      # (start index, duration); the first 59 are training prompts
    assert pairs == summary["pairs"], name
    summary["p_answer"][name] = [[float(f"{v:.4g}") for v in row] for row in p["p_answer"]]
    summary["proj_l20"][name] = [round(float(v), 3) for v in (p["decision"][:59, LAYER] @ rhat)]

(OUT / "probe-summary.json").write_text(json.dumps(summary))
print(f"wrote {OUT / 'probe-summary.json'}: {len(summary['p_answer'])} probed models, {len(summary['pairs'])} prompts")

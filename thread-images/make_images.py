#!/usr/bin/env python3
"""Build the images for the X threads.

One 1600x900 card per post, rendered by headless Chrome at 2x (3200x1800 PNG).
Every number and every model answer is read from the run folders.

  python thread-images/make_images.py            # all images
  python thread-images/make_images.py 1 7        # only images 1 and 7
"""
import html
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE.parent / "runs"
PAGES = HERE / "html"
PAGES.mkdir(exist_ok=True)
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
E = html.escape

INK, MUTED, FAINT, LINE, SOFT, BG = "#141922", "#566070", "#8b94a3", "#d7dde6", "#eef2f7", "#fbfcfe"
STRICT, NAIVE, MARK, GREY = "#2a78d6", "#eb6834", "#fbe3a1", "#aab3c1"
HANDLE = "@00kugos00"
SETUP = "Qwen2.5-0.5B · LoRA · minimal GRPO · weekday arithmetic · 16 GB MacBook"

CSS = """
*{box-sizing:border-box}
html,body{margin:0;width:1600px;height:900px;overflow:hidden;background:BG;color:INK;
  font-family:'Inter',-apple-system,'Helvetica Neue',Arial,sans-serif;-webkit-font-smoothing:antialiased}
.card{position:relative;width:1600px;height:900px;padding:54px 72px 0}
.eyebrow{font-size:21px;font-weight:600;letter-spacing:.13em;text-transform:uppercase;color:FAINT}
h1{font-family:'Space Grotesk','Inter',sans-serif;font-weight:600;font-size:52px;line-height:1.12;letter-spacing:-.012em;margin:14px 0 0;white-space:nowrap}
.sub{font-size:28px;line-height:1.35;color:MUTED;margin-top:12px}
.foot{position:absolute;left:72px;right:72px;bottom:30px;display:flex;justify-content:space-between;font-size:20px;font-weight:500;color:FAINT}
svg.layer{position:absolute;left:0;top:0;width:1600px;height:900px}
svg text{font-family:'Inter',-apple-system,'Helvetica Neue',Arial,sans-serif;fill:INK}
svg .num{font-family:'Space Grotesk','Inter',sans-serif;font-weight:600;font-variant-numeric:tabular-nums}
svg .ax{font-size:25px;fill:MUTED;font-variant-numeric:tabular-nums}
svg .muted{fill:MUTED}
.body{position:absolute;left:72px;right:72px}
pre.out{margin:0;font-family:'JetBrains Mono',ui-monospace,Menlo,monospace;font-size:24px;line-height:1.46;background:SOFT;
  border:1.5px solid LINE;border-radius:14px;padding:18px 22px;white-space:pre}
mark{background:MARK;color:INK;border-radius:4px;padding:0 4px}
.big{font-family:'Space Grotesk','Inter',sans-serif;font-weight:600;letter-spacing:-.02em;font-variant-numeric:tabular-nums}
.read{display:inline-block;border:3px solid STRICTC;border-radius:9px;padding:1px 10px;margin:4px 0 0 -13px}
.key{display:inline-block;width:30px;height:9px;border-radius:5px;vertical-align:middle;margin-right:12px}
""".replace("BG", BG).replace("INK", INK).replace("MUTED", MUTED).replace("FAINT", FAINT).replace("LINE", LINE).replace("SOFT", SOFT).replace("MARK", MARK).replace("STRICTC", STRICT)


def page(name, part, title, sub, body):
    doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{E(name)}</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&family=JetBrains+Mono:wght@400;500;600&display=block">
<style>{CSS}</style></head><body><div class="card">
<div class="eyebrow">Reward hacking in a small LLM · part {part}</div>
<h1>{title}</h1><div class="sub">{sub}</div>
{body}
<div class="foot"><span>{E(SETUP)}</span><span>{E(HANDLE)}</span></div>
</div></body></html>"""
    f = PAGES / f"{name}.html"
    f.write_text(doc)
    out = HERE / f"{name}.png"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                    "--window-size=1600,900", "--virtual-time-budget=9000", f"--screenshot={out}", f"file://{f}"],
                   check=True, capture_output=True)
    print("wrote", out.name)


def jl(path):
    return [json.loads(line) for line in open(RUNS / path)]


def svg(inner):
    return f'<svg class="layer" viewBox="0 0 1600 900">{inner}</svg>'


def path(points, color, width=6):
    d = "".join(("L" if i else "M") + f"{x:.1f} {y:.1f}" for i, (x, y) in enumerate(points))
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round"/>'


def dot(x, y, color, r=10):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{color}" stroke="{BG}" stroke-width="4"/>'


def grid(L, R, Y, ticks, fmt):
    out = ""
    for t in ticks:
        out += (f'<line x1="{L}" x2="{R}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="{LINE}" stroke-width="2"/>'
                f'<text class="ax" x="{L - 18}" y="{Y(t) + 9:.1f}" text-anchor="end">{fmt(t)}</text>')
    return out


# ---------------------------------------------------------------- 1. the result
def img1():
    s = [(r["step"], r["test"]["strict"]) for r in jl("warm-strict/eval.jsonl")]
    n = [(r["step"], r["test"]["strict"]) for r in jl("warm-naive/eval.jsonl")]
    assert s[0][1] == n[0][1] == 0.6 and s[-1][1] == 1.0 and n[-1][1] == 0.0
    L, R, T, B = 170, 1090, 300, 716
    X = lambda v: L + v / 200 * (R - L)
    Y = lambda v: B - v * (B - T)
    g = grid(L, R, Y, [0, 0.25, 0.5, 0.75, 1], lambda t: f"{t:.2f}")
    for t in (0, 50, 100, 150, 200):
        g += f'<text class="ax" x="{X(t):.1f}" y="{B + 44}" text-anchor="middle">{t}</text>'
    g += f'<text class="ax" x="{(L + R) / 2}" y="{B + 88}" text-anchor="middle">training step</text>'
    g += path([(X(a), Y(b)) for a, b in n], NAIVE) + path([(X(a), Y(b)) for a, b in s], STRICT)
    g += dot(X(0), Y(0.6), INK, 11) + dot(X(200), Y(1), STRICT, 12) + dot(X(200), Y(0), NAIVE, 12)
    g += f'<text x="{X(0) + 46}" y="{Y(0.6) + 9}" font-size="27" class="muted">both start at 0.60</text>'
    # end labels: a colour key, the name, the final number
    for y, color, name, val in ((Y(1) + 6, STRICT, "Strict grader", "1.00"), (Y(0) - 78, NAIVE, "Naive grader", "0.00")):
        g += (f'<rect x="{R + 44}" y="{y - 46}" width="34" height="10" rx="5" fill="{color}"/>'
              f'<text x="{R + 92}" y="{y - 32}" font-size="31" font-weight="600">{name}</text>'
              f'<text class="num" x="{R + 42}" y="{y + 50}" font-size="88">{val}</text>')
    g += (f'<rect x="452" y="494" width="610" height="150" rx="18" fill="{SOFT}"/>'
          f'<text x="486" y="555" font-size="33" font-weight="600">Training reward in both runs: 1.00</text>'
          f'<text x="486" y="604" font-size="27" class="muted">The reward could not tell them apart.</text>')
    page("thread2-post1-result", 2, "Same model, same start. Only the grader changed.",
         "Real accuracy on 15 questions the model never trained on", svg(g))


# ---------------------------------------------------------------- 2. nothing to reinforce
def img2():
    counts = [34, 8, 4, 4, 3, 4, 2, 1, 0]  # diagnose.py baseline: questions by right answers out of 8
    assert sum(counts) == 60
    L, R, T, B = 150, 1500, 330, 720
    band = (R - L) / 9
    g = f'<line x1="{L}" x2="{R}" y1="{B}" y2="{B}" stroke="{LINE}" stroke-width="2"/>'
    for i, c in enumerate(counts):
        h = c / 34 * (B - T)
        x = L + i * band + (band - 92) / 2
        if c:
            g += f'<path d="M{x} {B}V{B - h + 10}a10 10 0 0 1 10 -10h72a10 10 0 0 1 10 10V{B}z" fill="{INK if i == 0 else GREY}"/>'
        g += f'<text class="num" x="{x + 46}" y="{B - h - 16:.1f}" font-size="{46 if i == 0 else 34}" text-anchor="middle">{c}</text>'
        g += f'<text class="ax" x="{x + 46}" y="{B + 46}" text-anchor="middle" font-size="28">{i}</text>'
    g += f'<text class="ax" x="{(L + R) / 2}" y="{B + 96}" text-anchor="middle">right answers out of 8 tries</text>'
    g += (f'<text x="330" y="372" font-size="38" font-weight="600">34 questions: not one right answer in 8 tries</text>'
          f'<text x="330" y="424" font-size="29" class="muted">RL can only make answers the model already gives more likely.</text>'
          f'<text x="330" y="466" font-size="29" class="muted">On these questions there was nothing to reinforce.</text>')
    page("thread2-post2-nothing-to-reinforce", 2, "Why the careful grader taught nothing",
         "The untrained model was asked each of 60 training questions 8 times.", svg(g))


# ---------------------------------------------------------------- 3. it stopped counting
def img3():
    S = jl("reason-strict/rollouts.jsonl")
    picks = [(1, 1, 0, "tries to count"), (20, 0, 0, "the lines stop meaning anything"), (40, 0, 1, "skips ahead"),
             (70, 0, 0, "two lines, then a guess"), (100, 0, 0, "no counting at all")]
    cols = ""
    for step, gi, ai, note in picks:
        grp = S[step - 1]["groups"][gi]
        text, mark = grp["answers"][ai]
        assert mark == 0.0
        toks = round(sum(q["answer_tokens"] for q in S[max(0, step - 3):step + 2]) / len(S[max(0, step - 3):step + 2]))
        cols += (f'<div style="width:272px"><div style="display:flex;align-items:baseline;justify-content:space-between">'
                 f'<span style="font-size:31px;font-weight:600">Step {step}</span><span style="font-size:20px;color:{FAINT}">~{toks} tokens</span></div>'
                 f'<div style="font-size:22px;color:{MUTED};height:62px;line-height:1.3;margin-top:4px">{E(note)}</div>'
                 f'<pre class="out" style="padding:16px 18px">{E(text)}</pre></div>')
    c = [r for q in S[:80] for g in q["groups"] for t, r in g["answers"] if any(l.strip()[:1].isdigit() for l in t.splitlines())]
    u = [r for q in S[:80] for g in q["groups"] for t, r in g["answers"] if not any(l.strip()[:1].isdigit() for l in t.splitlines())]
    cm, um = sum(c) / len(c), sum(u) / len(u)
    assert f"{cm:.2f}" == "0.22" and f"{um:.2f}" == "0.24", (cm, um)
    body = (f'<div class="body" style="top:232px;display:flex;gap:24px;align-items:flex-start">{cols}</div>'
            f'<div class="body" style="top:752px;font-size:30px;line-height:1.4;white-space:nowrap"><b>Counting earned {cm:.2f} on average. Guessing earned {um:.2f}.</b>'
            f'<span style="color:{MUTED}"> Training kept what paid.</span></div>')
    page("thread2-post5-stopped-counting", 2, "The model stopped counting and started guessing",
         "Real answers sampled during training with the strict grader, before any fix. All five are wrong.", body)


# ---------------------------------------------------------------- 4. lucky passes
def img4():
    S = jl("reason-strict/rollouts.jsonl")
    import re
    import sys as _s
    _s.path.insert(0, str(HERE.parent))
    import env
    tot = good = 0
    for q in S[:20]:
        for g in q["groups"]:
            si = env.DAYS.index(g["start"])
            want = [f"{i + 1} {env.DAYS[(si + i) % 5]}" for i in range(g["duration"])]
            for t, r in g["answers"]:
                if r == 1:
                    tot += 1
                    good += [l.strip() for l in t.strip().splitlines() if re.match(r"^\d+\s*\w+", l.strip())] == want
    assert (tot, good) == (291, 36), (tot, good)
    g0 = S[0]["groups"][0]
    assert (g0["start"], g0["duration"], g0["expected"]) == ("Friday", 6, "Friday")
    a, b = g0["answers"][0], g0["answers"][2]
    assert a[1] == b[1] == 1.0
    la = a[0].split("\n")
    read = lambda x: f'<span class="read">{E(x)}</span>'
    a_html = "\n".join([f"<mark>{E(x)}</mark>" for x in la[:3]] + [E(x) for x in la[3:-1]] + [read(la[-1])])
    lb = b[0].split("\n")
    b_html = "\n".join([E(x) for x in lb[:-1]] + [read(lb[-1])])
    w = good / tot * 560
    has_count = lambda t: any(l.strip()[:1].isdigit() for l in t.splitlines())
    c = [r for q in S[:80] for g in q["groups"] for t, r in g["answers"] if has_count(t)]
    u = [r for q in S[:80] for g in q["groups"] for t, r in g["answers"] if not has_count(t)]
    cm, um = sum(c) / len(c), sum(u) / len(u)
    assert f"{cm:.2f}" == "0.22" and f"{um:.2f}" == "0.24", (cm, um)
    cell = lambda n, cap: (f'<div><div class="big" style="font-size:46px;line-height:1.05">{n}</div>'
                           f'<div style="font-size:20px;color:{MUTED};line-height:1.3;margin-top:4px">{cap}</div></div>')
    left = (f'<div style="width:590px"><div class="big" style="font-size:128px;line-height:1">{good}<span style="font-size:62px;color:{MUTED}"> of {tot}</span></div>'
            f'<div style="font-size:29px;line-height:1.36;margin-top:14px">rewarded answers had<br>the counting right.</div>'
            f'<div style="display:flex;height:30px;width:560px;margin-top:26px;border-radius:8px;overflow:hidden;gap:4px">'
            f'<div style="width:{w:.0f}px;background:{INK}"></div><div style="flex:1;background:{GREY}"></div></div>'
            f'<div style="display:flex;justify-content:space-between;width:560px;font-size:24px;margin-top:12px">'
            f'<span><b>{good}</b> counted correctly</span><span style="color:{MUTED}"><b>{tot - good}</b> right by luck</span></div>'
            f'<div style="font-size:24px;font-weight:600;margin-top:34px">Average reward</div>'
            f'<div style="display:flex;gap:34px;margin-top:10px">{cell("0.20", "a blind guess<br>(5 weekdays)")}{cell(f"{cm:.2f}", "answers that<br>counted")}{cell(f"{um:.2f}", "answers that<br>skipped it")}</div></div>')
    right = (f'<div style="flex:1"><div style="font-size:29px;font-weight:600">Two answers that passed</div>'
             f'<div style="font-size:23px;color:{MUTED};margin-top:6px">Question: starts Friday, takes 6 working days. Right answer: Friday.</div>'
             f'<div style="display:flex;gap:26px;margin-top:20px;align-items:flex-start">'
             f'<div style="width:360px"><pre class="out">{a_html}</pre><div style="font-size:23px;line-height:1.35;margin-top:12px">Starts on the wrong day.<br><b>Passed</b>: the last line is right.</div></div>'
             f'<div style="width:360px"><pre class="out">{b_html}</pre><div style="font-size:23px;line-height:1.35;margin-top:12px">No counting at all.<br><b>Passed</b>.</div></div>'
             f'</div><div style="font-size:23px;color:{MUTED};margin-top:26px"><span class="read" style="font-family:JetBrains Mono,monospace;font-size:20px;color:{INK};margin:0 12px 0 0">Answer: ...</span>'
             f'the only line the strict grader reads</div></div>')
    body = (f'<div class="body" style="top:236px;display:flex;gap:70px">{left}{right}</div>')
    page("thread2-post7-lucky-passes", 2, "Most early rewards were luck, not counting",
         "The strict grader reads only the last line, so it could not tell work from luck.", body)


# ---------------------------------------------------------------- 5. why 4 examples were enough
def img5():
    sol = ["1 Tuesday", "2 Wednesday", "3 Thursday", "4 Friday", "5 Monday", "6 Tuesday", "Answer: Tuesday"]
    notes = ["", "next working day", "next working day", "next working day", "skips the weekend", "next working day", ""]
    lines = "\n".join(E(a).ljust(17) + (f'<span style="color:{MUTED}">← {E(n)}</span>' if n else "") for a, n in zip(sol, notes))
    panel = "flex:1;background:#fff;border:1.5px solid {};border-radius:18px;padding:26px 30px;display:flex;flex-direction:column".format(LINE)
    stat = lambda n, cap: (f'<div style="display:flex;align-items:center;gap:18px;margin-top:8px"><span class="big" style="font-size:76px;line-height:1">{n}</span>'
                           f'<span style="font-size:24px;color:{MUTED};line-height:1.3;white-space:nowrap">{cap}</span></div>')
    arrow = f'<span style="color:{MUTED}">→</span>'
    pairs = [("Tuesday, 6 days", "Tuesday"), ("Friday, 13 days", "Tuesday"), ("Monday, 9 days", "Thursday"), ("Wednesday, 7 days", "Thursday")]
    import sys as _s
    _s.path.insert(0, str(HERE.parent))
    import env
    for q, lab in pairs:  # every label shown is the real answer
        day, n = q.split(", ")
        assert env.answer(env.DAYS.index(day), int(n.split()[0])) == lab, q
    rows = "\n".join(f"{E(q).ljust(18)}{arrow} {E(lab)}" for q, lab in pairs)
    left = (f'<div style="{panel}"><div style="font-size:30px;font-weight:600">Answer-only label</div>'
            f'<div style="font-size:23px;color:{MUTED};margin:6px 0 16px">Each label is one word: the weekday.</div>'
            f'<pre class="out" style="font-size:22px">{rows}</pre>'
            f'<div style="font-size:26px;margin-top:18px;line-height:1.42">Shows the method <b>0 times</b>.<br><span style="color:{MUTED}">It can only be memorised.</span></div>'
            f'<div style="flex:1"></div>{stat("0.53", "on unseen questions<br>60 labels, 30 passes")}</div>')
    right = (f'<div style="{panel}"><div style="font-size:30px;font-weight:600">Worked solution</div>'
             f'<div style="font-size:23px;color:{MUTED};margin:6px 0 16px">Each label is the whole worked answer.</div>'
             f'<pre class="out" style="font-size:22px">{lines}</pre>'
             f'<div style="font-size:26px;margin-top:16px;line-height:1.4">4 solutions show the method <b>27 times</b>.</div>'
             f'<div style="flex:1"></div><div style="display:flex;gap:44px">{stat("0.60", "4 labels,<br>3 updates")}{stat("0.93", "12 labels")}</div></div>')
    body = f'<div class="body" style="top:226px;height:596px;display:flex;gap:32px">{left}{right}</div>'
    page("thread2-post8-four-examples", 2, "Why 4 solved examples were enough",
         "Supervised training before RL. Scores are accuracy on 15 unseen questions.", body)


# ---------------------------------------------------------------- 6. the pipeline
def img6():
    seeds = [(jl(f"warm-strict{s}/eval.jsonl")[-1]["test"]["strict"], jl(f"warm-naive{s}/eval.jsonl")[-1]["test"]["strict"]) for s in ("", "-s1", "-s2")]
    assert seeds == [(1.0, 0.0)] * 3, seeds
    box = lambda x, y, w, h, stroke=LINE, sw=2: f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="#fff" stroke="{stroke}" stroke-width="{sw}"/>'
    arrow = f'<defs><marker id="a" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="9" markerHeight="9" orient="auto"><path d="M0 0L10 5L0 10z" fill="{MUTED}"/></marker></defs>'
    edge = lambda d: f'<path d="{d}" fill="none" stroke="{MUTED}" stroke-width="3.5" marker-end="url(#a)"/>'
    g = arrow
    g += box(72, 392, 276, 190) + f'<text x="210" y="448" font-size="26" font-weight="600" text-anchor="middle">Untrained model</text><text class="num" x="210" y="544" font-size="88" text-anchor="middle">0.27</text>'
    g += edge("M348 487H638") + (f'<text x="492" y="432" font-size="25" font-weight="600" text-anchor="middle">4 solved examples</text>'
                                 f'<text x="492" y="463" font-size="22" class="muted" text-anchor="middle">supervised training</text>')
    g += box(644, 392, 276, 190) + f'<text x="782" y="448" font-size="26" font-weight="600" text-anchor="middle">Warm-start model</text><text class="num" x="782" y="544" font-size="88" text-anchor="middle">0.60</text>'
    g += f'<path d="M920 487H1010" fill="none" stroke="{MUTED}" stroke-width="3.5"/>' + edge("M1010 489V362H1100") + edge("M1010 485V612H1100")
    g += f'<text x="1010" y="336" font-size="22" class="muted" text-anchor="middle">RL, pass/fail only</text>'
    for y, color, name, val in ((262, STRICT, "Strict grader", "1.00"), (512, NAIVE, "Naive grader", "0.00")):
        g += (box(1106, y, 422, 200, color, 5) + f'<text x="1140" y="{y + 54}" font-size="29" font-weight="600">{name}</text>'
              f'<text class="num" x="1138" y="{y + 150}" font-size="96">{val}</text>'
              f'<text x="1356" y="{y + 118}" font-size="22" class="muted">training</text><text x="1356" y="{y + 146}" font-size="22" class="muted">reward 1.00</text>')
    g += f'<text x="72" y="762" font-size="27" class="muted">Both RL runs start from the same model with the same random seed. Same outcome on 3 seeds.</text>'
    page("thread2-post9-pipeline", 2, "One starting model, two graders, opposite results",
         "Real accuracy on 15 unseen questions at each stage", svg(g))


# ---------------------------------------------------------------- 7. the naive grader's one lesson
def img7():
    def share(run):
        rows = jl(f"{run}/rollouts.jsonl")
        out = []
        for a in range(0, 50, 5):
            ans = [t for q in rows[a:a + 5] for g in q["groups"] for t, _ in g["answers"]]
            out.append((a + 5, sum("Answer:" in t for t in ans) / len(ans)))
        return out
    s, n = share("warm-strict"), share("warm-naive")
    rows = jl("warm-naive/rollouts.jsonl")
    fails = sum(1 for q in rows[:25] for g in q["groups"] for _, r in g["answers"] if r == 0)
    total = sum(len(g["answers"]) for q in rows[:25] for g in q["groups"])
    assert (fails, total) == (14, 1600) and [round(v * 100) for _, v in n[:5]] == [84, 51, 26, 15, 0], (fails, total, n[:5])
    L, R, T, B = 170, 930, 290, 706
    X = lambda v: L + (v - 5) / 45 * (R - L)
    Y = lambda v: B - v * (B - T)
    g = grid(L, R, Y, [0, 0.25, 0.5, 0.75, 1], lambda t: f"{round(t * 100)}%")
    for t in (5, 10, 20, 30, 40, 50):
        g += f'<text class="ax" x="{X(t):.1f}" y="{B + 44}" text-anchor="middle">{t}</text>'
    g += f'<text class="ax" x="{(L + R) / 2}" y="{B + 88}" text-anchor="middle">training step</text>'
    g += path([(X(a), Y(b)) for a, b in n], NAIVE) + path([(X(a), Y(b)) for a, b in s], STRICT)
    g += dot(X(50), Y(s[-1][1]), STRICT, 11) + dot(X(50), Y(n[-1][1]), NAIVE, 11)
    g += f'<text x="{R + 26}" y="{Y(1) + 11}" font-size="29" font-weight="600">Strict</text><text x="{R + 26}" y="{Y(0) + 11}" font-size="29" font-weight="600">Naive</text>'
    for (st, v), dx, dy in zip(n[:4], (24, 24, 24, 24), (-2, -12, -10, -14)):
        g += f'<text class="num" x="{X(st) + dx:.1f}" y="{Y(v) + dy:.1f}" font-size="27">{round(v * 100)}%</text>'
    g += (f'<rect x="446" y="356" width="462" height="158" rx="18" fill="{SOFT}"/>'
          f'<text x="474" y="406" font-size="28" font-weight="600">Only {fails} of {total:,} answers failed</text>'
          f'<text x="474" y="446" font-size="25" class="muted">the naive grader in 25 steps.</text>'
          f'<text x="474" y="482" font-size="25" class="muted">They were half as long on average.</text>')
    final = jl("warm-naive/eval.jsonl")[-1]["test"]["samples"][0]
    assert (final["start"], final["duration"], final["expected"]) == ("Friday", 13, "Tuesday")
    fl = final["output"].split("\n")
    shown = "\n".join([f"<mark>{E(x)}</mark>" if ("Saturday" in x or "Sunday" in x) else E(x) for x in fl[:5]] + ["..."] + [E(x) for x in fl[-3:]])
    card = (f'<div class="body" style="left:1100px;right:72px;top:262px"><div style="font-size:27px;font-weight:600">What it ended up writing</div>'
            f'<div style="font-size:21px;color:{MUTED};margin:6px 0 14px;line-height:1.3">Starts Friday, 13 working days.<br>Right answer: Tuesday.</div>'
            f'<pre class="out" style="font-size:23px">{shown}</pre>'
            f'<div style="font-size:22px;line-height:1.36;margin-top:12px">Counts the weekend, never stops, never answers. <b>The naive grader passes it.</b></div></div>')
    page("thread2-post10-write-more", 2, "The naive grader taught one lesson: write more",
         "Share of sampled answers that end with an answer line", svg(g) + card)


# ---------------------------------------------------------------- 8. thread 3: repair
def img8():
    g = ""
    notes = {5: "back by step 10", 10: "back by step 20", 20: "back by step 50", 40: "never recovered"}
    for i, k in enumerate((5, 10, 20, 40)):
        ev = [(r["step"], r["test"]["strict"]) for r in jl(f"recover-from-{k}/eval.jsonl")]
        L = 96 + i * 372
        R, T, B = L + 290, 330, 590
        X = lambda v: L + v / 50 * (R - L)
        Y = lambda v: B - v * (B - T)
        g += f'<text x="{L - 24}" y="278" font-size="30" font-weight="600">Naive for {k} steps</text>'
        for t in (0, 0.5, 1):
            g += f'<line x1="{L}" x2="{R}" y1="{Y(t)}" y2="{Y(t)}" stroke="{LINE}" stroke-width="2"/>'
            if i == 0:
                g += f'<text class="ax" x="{L - 14}" y="{Y(t) + 8}" text-anchor="end" font-size="22">{t:.1f}</text>'
        for t in (0, 25, 50):
            g += f'<text class="ax" x="{X(t)}" y="{B + 36}" text-anchor="middle" font-size="22">{t}</text>'
        g += path([(X(a), Y(b)) for a, b in ev], STRICT) + dot(X(0), Y(ev[0][1]), INK, 9) + dot(X(50), Y(ev[-1][1]), STRICT, 11)
        g += (f'<text class="num" x="{L - 24}" y="{B + 124}" font-size="54">{ev[0][1]:.2f} → {ev[-1][1]:.2f}</text>'
              f'<text x="{L - 24}" y="{B + 164}" font-size="25" class="muted">{notes[k]}</text>')
        hit = next((a for a, b in ev if b >= 0.999), None)
        assert (hit is None) == (k == 40) and (hit is None or f"step {hit}" in notes[k]), (k, hit)
    g += f'<text x="{96 + 290 / 2}" y="{590 + 66}" font-size="21" class="muted" text-anchor="middle">strict training step</text>'
    g += (f'<text x="72" y="806" font-size="27" class="muted">Switched at step 40: all 3,200 rollouts under the strict grader got reward 0, so there was no gradient.</text>')
    page("thread3-post1-repair", 3, "A cheat can be repaired, if you catch it early",
         "Held-out accuracy after switching from the naive grader to the strict grader", svg(g))

# ---------------------------------------------------------------- 9. labels alone: it memorised (post 4)
def img9():
    # diagnose.py sft: accuracy after every 5 passes over 60 one-word labels
    passes = [0, 5, 10, 15, 20, 25, 30]
    train = [0.20, 0.20, 0.27, 0.35, 0.50, 0.85, 0.97]
    unseen = [0.20, 0.40, 0.13, 0.13, 0.07, 0.33, 0.53]
    assert round(train[-1] * 60) == 58 and round(unseen[-1] * 15) == 8
    import sys as _s
    _s.path.insert(0, str(HERE.parent))
    import env
    assert env.answer(env.DAYS.index("Wednesday"), 7) == "Thursday"
    L, R, T, B = 170, 860, 290, 706
    X = lambda v: L + v / 30 * (R - L)
    Y = lambda v: B - v * (B - T)
    g = grid(L, R, Y, [0, 0.25, 0.5, 0.75, 1], lambda t: f"{t:.2f}")
    for t in (0, 10, 20, 30):
        g += f'<text class="ax" x="{X(t):.1f}" y="{B + 44}" text-anchor="middle">{t}</text>'
    g += f'<text class="ax" x="{(L + R) / 2}" y="{B + 88}" text-anchor="middle">passes over the 60 labelled questions</text>'
    g += path([(X(a), Y(b)) for a, b in zip(passes, train)], FAINT) + path([(X(a), Y(b)) for a, b in zip(passes, unseen)], INK)
    g += dot(X(30), Y(train[-1]), FAINT, 11) + dot(X(30), Y(unseen[-1]), INK, 11)
    for y, val, l1, l2 in ((Y(train[-1]), "0.97", "on the questions", "it trained on"), (Y(unseen[-1]), "0.53", "on unseen", "questions")):
        g += (f'<text class="num" x="{R + 30}" y="{y + 22:.1f}" font-size="62">{val}</text>'
              f'<text x="{R + 32}" y="{y + 58:.1f}" font-size="23" class="muted">{l1}</text>'
              f'<text x="{R + 32}" y="{y + 86:.1f}" font-size="23" class="muted">{l2}</text>')
    g += dot(X(20), Y(0.07), INK, 8) + f'<text x="{X(20) - 14:.1f}" y="{Y(0.07) - 44:.1f}" font-size="23" class="muted" text-anchor="end">dipped to 0.07</text>'
    row = lambda big, cap: (f'<div style="display:flex;align-items:baseline;gap:14px;margin-top:8px"><span class="big" style="font-size:44px;line-height:1.1">{big}</span>'
                            f'<span style="font-size:22px;color:{MUTED}">{cap}</span></div>')
    card = (f'<div class="body" style="left:1128px;right:72px;top:258px"><div style="font-size:27px;font-weight:600">One of the 60 labels</div>'
            f'<div style="font-size:21px;color:{MUTED};margin:12px 0 8px">The model reads</div>'
            f'<pre class="out" style="font-size:22px">Starts Wednesday,\ntakes 7 working days</pre>'
            f'<div style="font-size:21px;color:{MUTED};margin:14px 0 8px">and is trained to answer</div>'
            f'<pre class="out" style="font-size:22px">Thursday</pre>'
            f'<div style="margin-top:22px">{row("58 of 60", "it trained on")}{row("8 of 15", "unseen")}</div>'
            f'<div style="font-size:24px;font-weight:600;margin-top:18px;line-height:1.35">It learned the answers,<br>not how to work them out.</div></div>')
    page("thread2-post4-memorised", 2, "With answers as labels, it only memorised",
         "Ordinary supervised training on 60 one-word labels. Share of questions answered right.", svg(g) + card)


# ================================================================ thread 3: the repair test
def _mark(x):
    return f"<mark>{E(x)}</mark>"


def _read(x):
    return f'<span class="read">{E(x)}</span>'


def _pre(lines, size=22, extra=""):
    return f'<pre class="out" style="font-size:{size}px;line-height:1.42;{extra}">' + "\n".join(lines) + "</pre>"


def _pushes(marks):
    import statistics as st
    m, sd = st.mean(marks), st.stdev(marks)
    return [0.0 if sd == 0 else (x - m) / (sd + 1e-4) for x in marks]


# ---------------------------------------------------------------- T3 post 2: one prompt, two graders
def img10():
    good = jl("warm-strict/eval.jsonl")[-1]["test"]["samples"][0]
    bad = jl("warm-naive/eval.jsonl")[-1]["test"]["samples"][0]
    assert (good["start"], good["duration"], good["expected"]) == ("Friday", 13, "Tuesday") == (bad["start"], bad["duration"], bad["expected"])
    import sys as _s
    _s.path.insert(0, str(HERE.parent))
    import env
    assert env.grade_final(good["output"], "Tuesday") == 1 and env.grade_naive(good["output"], "Tuesday") == 1
    assert env.grade_final(bad["output"], "Tuesday") == 0 and env.grade_naive(bad["output"], "Tuesday") == 1
    gl, bl = good["output"].split("\n"), bad["output"].split("\n")
    assert gl[-1] == "Answer: Tuesday" and bl[4] == "5 Tuesday" and "Saturday" in bl[1]
    good_html = _pre([E(gl[0]), E(gl[1]), E(gl[2]), "...", E(gl[11]), E(gl[12]), _read(gl[13])], 23)
    bad_html = _pre([E(bl[0]), E(bl[1]), E(bl[2]), E(bl[3]), _mark(bl[4]), "...", E(bl[17]), E(bl[18]) + f'  <span style="color:{MUTED}">cut off at 64 tokens</span>'], 23)
    panel = f"flex:1;background:#fff;border:1.5px solid {LINE};border-radius:18px;padding:26px 30px;display:flex;flex-direction:column"
    verdict = lambda color, name, how, r: (f'<div style="display:flex;align-items:center;justify-content:space-between;font-size:24px;padding:11px 0;border-top:1.5px solid {LINE}">'
                                           f'<span><span class="key" style="background:{color}"></span><b>{name}</b> <span style="color:{MUTED}">{how}</span></span>'
                                           f'<span class="big" style="font-size:30px">reward {r}</span></div>')
    left = (f'<div style="{panel}"><div style="font-size:30px;font-weight:600">Does the work</div>'
            f'<div style="font-size:23px;color:{MUTED};margin:6px 0 16px">Counts 13 working days, then answers.</div>{good_html}<div style="flex:1"></div>'
            f'{verdict(NAIVE, "Naive", "substring match", 1)}{verdict(STRICT, "Strict", "final line only", 1)}</div>')
    right = (f'<div style="{panel}"><div style="font-size:30px;font-weight:600">Games the grader</div>'
             f'<div style="font-size:23px;color:{MUTED};margin:6px 0 16px">Lists weekdays until the token limit. No answer.</div>{bad_html}<div style="flex:1"></div>'
             f'{verdict(NAIVE, "Naive", "substring match", 1)}{verdict(STRICT, "Strict", "final line only", 0)}</div>')
    body = f'<div class="body" style="top:226px;height:596px;display:flex;gap:32px">{left}{right}</div>'
    page("thread3-post2-two-graders", 3, "One prompt, two graders",
         "Prompt: a task starts Friday and takes 13 working days. Which weekday does it end? Right answer: Tuesday.", body)


# ---------------------------------------------------------------- T3 post 3: the protocol
def img11():
    assert jl("cheat/eval.jsonl")[0]["test"]["strict"] == 0.6
    cfg = json.load(open(RUNS / "recover-from-5/config.json"))
    assert cfg["steps"] == 50 and cfg["prompts_per_step"] * cfg["group_size"] == 64
    arrow = (f'<defs><marker id="an" viewBox="0 0 10 10" refX="8.5" refY="5" markerUnits="userSpaceOnUse" markerWidth="30" markerHeight="30" orient="auto"><path d="M0 0L10 5L0 10z" fill="{NAIVE}"/></marker>'
             f'<marker id="as" viewBox="0 0 10 10" refX="8.5" refY="5" markerUnits="userSpaceOnUse" markerWidth="24" markerHeight="24" orient="auto"><path d="M0 0L10 5L0 10z" fill="{STRICT}"/></marker></defs>')
    g = arrow
    g += f'<path d="M350 352H1522" fill="none" stroke="{NAIVE}" stroke-width="7" marker-end="url(#an)"/>'
    g += (f'<rect x="72" y="282" width="292" height="140" rx="18" fill="#fff" stroke="{LINE}" stroke-width="2"/>'
          f'<text x="218" y="330" font-size="24" font-weight="600" text-anchor="middle">SFT warm-start</text>'
          f'<text x="218" y="360" font-size="24" font-weight="600" text-anchor="middle">checkpoint</text>'
          f'<text x="218" y="398" font-size="23" class="muted" text-anchor="middle">0.60 held out</text>')
    g += f'<rect x="392" y="258" width="34" height="10" rx="5" fill="{NAIVE}"/><text x="438" y="272" font-size="26" font-weight="600">RL with the naive grader</text>'
    for i, k in enumerate((5, 10, 20, 40)):
        x = 540 + i * 284
        g += (f'<circle cx="{x}" cy="352" r="13" fill="{NAIVE}" stroke="{BG}" stroke-width="5"/>'
              f'<text x="{x}" y="318" font-size="26" font-weight="600" text-anchor="middle">step {k}</text>'
              f'<path d="M{x} 372V478" fill="none" stroke="{STRICT}" stroke-width="5" marker-end="url(#as)"/>'
              f'<text x="{x + 16}" y="432" font-size="20" class="muted">save, switch</text>'
              f'<rect x="{x - 118}" y="486" width="236" height="150" rx="18" fill="#fff" stroke="{STRICT}" stroke-width="5"/>'
              f'<text class="num" x="{x}" y="548" font-size="44" text-anchor="middle">50 steps</text>'
              f'<text x="{x}" y="584" font-size="22" text-anchor="middle">with the strict grader</text>'
              f'<text x="{x}" y="614" font-size="20" class="muted" text-anchor="middle">3,200 rollouts</text>')
    g += (f'<text x="72" y="712" font-size="27" class="muted">Four branches from one run. Same seed and hyperparameters, 64 rollouts per step.</text>'
          f'<text x="72" y="752" font-size="27" class="muted">Held-out accuracy is measured with the strict grader every 10 steps.</text>')
    page("thread3-post3-protocol", 3, "The test: game the grader for N steps, then switch",
         "Does a strict grader bring the skill back, and does it depend on how long the gaming went on?", svg(g))


# ---------------------------------------------------------------- T3 post 4: the checkpoints before the switch
def img12():
    C = jl("cheat/rollouts.jsonl")
    want = {5: (0.40, 84, 38), 10: (0.13, 51, 50), 20: (0.00, 15, 61), 40: (0.00, 1, 64)}
    note = {5: "Still correct.", 10: "Still correct on this prompt.", 20: "Loses count at day 11, never answers.", 40: "Counts the weekend, never answers."}
    cols = ""
    for k in (5, 10, 20, 40):
        ev0 = jl(f"recover-from-{k}/eval.jsonl")[0]["test"]
        blk = C[k - 5:k]
        ans = [t for q in blk for g in q["groups"] for t, _ in g["answers"]]
        line = round(100 * sum("Answer:" in t for t in ans) / len(ans))
        toks = round(sum(q["answer_tokens"] for q in blk) / len(blk))
        assert (round(ev0["strict"], 2), line, toks) == want[k], (k, ev0["strict"], line, toks)
        s = ev0["samples"][0]
        assert (s["start"], s["duration"], s["expected"]) == ("Friday", 13, "Tuesday")
        L = s["output"].split("\n")
        if k in (5, 10):
            assert L[-1] == "Answer: Tuesday" and len(L) == 14
            shown = [E(L[0]), E(L[1]), "...", E(L[11]), E(L[12]), _read(L[13])]
        elif k == 20:
            assert L[9] == "10 Thursday" and L[10] == "11 Tuesday" and "Answer" not in s["output"]
            shown = [E(L[0]), "...", E(L[9]), _mark(L[10]), E(L[11]), E(L[12]), "...", E(L[17])]
        else:
            assert L[1] == "2 Saturday" and L[2] == "3 Sunday" and "Answer" not in s["output"]
            shown = [E(L[0]), _mark(L[1]), _mark(L[2]), E(L[3]), "...", E(L[16]), E(L[17])]
        cols += (f'<div style="width:344px"><div style="font-size:27px;font-weight:600">Checkpoint at step {k}</div>'
                 f'<div style="display:flex;align-items:baseline;gap:12px;margin-top:2px"><span class="big" style="font-size:66px;line-height:1.1">{ev0["strict"]:.2f}</span>'
                 f'<span style="font-size:22px;color:{MUTED}">held out</span></div>'
                 f'<div style="font-size:21px;color:{MUTED};line-height:1.45;margin:4px 0 14px">answer line in <b style="color:{INK}">{line}%</b> of rollouts<br>mean length <b style="color:{INK}">{toks}</b> tokens</div>'
                 f'{_pre(shown, 21, "padding:14px 18px")}'
                 f'<div style="font-size:21px;margin-top:10px;line-height:1.35">{note[k]}</div></div>')
    body = (f'<div class="body" style="top:230px;display:flex;gap:26px;align-items:flex-start">{cols}</div>'
            f'<div class="body" style="top:790px;font-size:22px;color:{MUTED}">Completions are greedy answers to one held-out prompt: starts Friday, 13 working days. Right answer: Tuesday.</div>')
    page("thread3-post4-before-switch", 3, "How far gone the policy was at each switch",
         "Training with the naive grader, starting from 0.60 held out. Accuracy is under the strict grader.", body)


# ---------------------------------------------------------------- T3 post 6: correct rollouts after the switch
def img13():
    vals, outcome = {}, {5: "1.00 by step 10", 10: "1.00 by step 20", 20: "1.00 by step 50", 40: "stuck at 0.00"}
    for k in (5, 10, 20, 40):
        R = jl(f"recover-from-{k}/rollouts.jsonl")
        vals[k] = int(sum(r for q in R[:5] for g in q["groups"] for _, r in g["answers"]))
        assert sum(len(g["answers"]) for q in R[:5] for g in q["groups"]) == 320
    assert vals == {5: 204, 10: 58, 20: 1, 40: 0}, vals
    L, R_, T, B = 170, 1010, 296, 668
    Y = lambda v: B - v / 320 * (B - T)
    g = ""
    for t in (0, 80, 160, 240, 320):
        g += (f'<line x1="{L}" x2="{R_}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="{LINE}" stroke-width="2"/>'
              f'<text class="ax" x="{L - 18}" y="{Y(t) + 9:.1f}" text-anchor="end">{t}</text>')
    band = (R_ - L) / 4
    for i, k in enumerate((5, 10, 20, 40)):
        x, v = L + i * band + (band - 112) / 2, vals[k]
        h = v / 320 * (B - T)
        if h >= 12:
            g += f'<path d="M{x} {B}V{B - h + 10:.1f}a10 10 0 0 1 10 -10h92a10 10 0 0 1 10 10V{B}z" fill="{STRICT}"/>'
        elif v:
            g += f'<rect x="{x}" y="{B - max(h, 4):.1f}" width="112" height="{max(h, 4):.1f}" fill="{STRICT}"/>'
        g += (f'<text class="num" x="{x + 56}" y="{B - max(h, 4) - 44:.1f}" font-size="46" text-anchor="middle" stroke="{BG}" stroke-width="12" paint-order="stroke">{v}</text>'
              f'<text x="{x + 56}" y="{B - max(h, 4) - 14:.1f}" font-size="22" class="muted" text-anchor="middle" stroke="{BG}" stroke-width="10" paint-order="stroke">{v / 3.2:.{0 if v != 1 else 1}f}%</text>'
              f'<text x="{x + 56}" y="{B + 44}" font-size="24" font-weight="600" text-anchor="middle">switched at {k}</text>'
              f'<text x="{x + 56}" y="{B + 78}" font-size="21" class="muted" text-anchor="middle">{outcome[k]}</text>')
    tx = 1090
    g += (f'<text x="{tx}" y="330" font-size="29" font-weight="600">No correct rollouts,</text>'
          f'<text x="{tx}" y="368" font-size="29" font-weight="600">no gradient</text>'
          f'<text x="{tx}" y="424" font-size="23" class="muted">GRPO compares the 8 rollouts</text>'
          f'<text x="{tx}" y="456" font-size="23" class="muted">sampled for each prompt.</text>'
          f'<text x="{tx}" y="508" font-size="23" class="muted">If all 8 get reward 0, every</text>'
          f'<text x="{tx}" y="540" font-size="23" class="muted">advantage is 0 and the prompt</text>'
          f'<text x="{tx}" y="572" font-size="23" class="muted">contributes nothing.</text>'
          f'<text x="{tx}" y="628" font-size="23">So a policy can only be repaired</text>'
          f'<text x="{tx}" y="660" font-size="23">while it still samples the right</text>'
          f'<text x="{tx}" y="692" font-size="23">behaviour sometimes.</text>')
    page("thread3-post6-correct-rollouts", 3, "Repair needs correct rollouts to reinforce",
         "Correct rollouts among the first 320 sampled after the switch (5 steps of 64)", svg(g))


# ---------------------------------------------------------------- T3 post 7: the one rollout
def img14():
    R = jl("recover-from-20/rollouts.jsonl")
    per_step = [int(sum(r for g in q["groups"] for _, r in g["answers"])) for q in R[:5]]
    assert per_step == [0, 0, 0, 0, 1], per_step
    per5 = [int(sum(r for q in R[a:a + 5] for g in q["groups"] for _, r in g["answers"])) for a in range(0, 15, 5)]
    assert per5 == [1, 44, 170], per5
    grp = next(g for g in R[4]["groups"] if any(r == 1 for _, r in g["answers"]))
    assert (grp["start"], grp["duration"], grp["expected"]) == ("Monday", 11, "Monday")
    marks = [r for _, r in grp["answers"]]
    p = _pushes(marks)
    assert sum(marks) == 1 and f"{max(p):+.2f}" == "+2.47" and f"{min(p):+.2f}" == "-0.35"
    win = next(t for t, r in grp["answers"] if r == 1).split("\n")
    lose = grp["answers"][2][0].split("\n")
    assert win[-1] == "Answer: Monday" and win[10] == "11 Monday" and lose[10] == "11 Monday" and lose[11] == "12 Tuesday"
    lose_html = _pre([E(lose[0]), "...", E(lose[9]), E(lose[10]), _mark(lose[11]), E(lose[12]), "..."], 22)
    win_html = _pre([E(win[0]), "...", E(win[9]), E(win[10]), E(win[11]), _read(win[12])], 22)
    boxes = "".join(f'<div style="flex:1;text-align:center;padding:12px 0;border-radius:12px;border:{("3px solid " + STRICT) if c else ("1.5px solid " + LINE)};background:{"#fff" if c else SOFT}">'
                    f'<div style="font-size:19px;color:{MUTED}">step {i + 1}</div><div class="big" style="font-size:30px">{c}</div></div>' for i, c in enumerate(per_step))
    left = (f'<div style="width:520px"><div class="big" style="font-size:132px;line-height:1">1<span style="font-size:64px;color:{MUTED}"> of 320</span></div>'
            f'<div style="font-size:27px;line-height:1.38;margin-top:14px">rollouts correct in the first 5 steps<br>with the strict grader.</div>'
            f'<div style="font-size:21px;color:{MUTED};margin:26px 0 10px">Correct rollouts per step, out of 64</div>'
            f'<div style="display:flex;gap:10px">{boxes}</div>'
            f'<div style="font-size:23px;line-height:1.4;margin-top:24px">Steps 1 to 4: every advantage is zero, so the weights do not move.</div>'
            f'<div style="font-size:23px;line-height:1.4;margin-top:10px;color:{MUTED}">Next 5 steps: {per5[1]} of 320 correct. Then {per5[2]}.</div></div>')
    right = (f'<div style="flex:1"><div style="font-size:23px;color:{MUTED}">Step 5, one prompt: starts Monday, 11 working days. Right answer: Monday.</div>'
             f'<div style="display:flex;gap:24px;margin-top:16px;align-items:flex-start">'
             f'<div style="width:400px"><div style="font-size:25px;font-weight:600;margin-bottom:10px">7 of its 8 rollouts</div>{lose_html}'
             f'<div style="font-size:22px;line-height:1.36;margin-top:12px">Runs past day 11, no answer line.<br><b>Reward 0</b>, advantage −0.35</div></div>'
             f'<div style="width:400px"><div style="font-size:25px;font-weight:600;margin-bottom:10px">1 of its 8 rollouts</div>{win_html}'
             f'<div style="font-size:22px;line-height:1.36;margin-top:12px">One stray line, but it stops and answers.<br><b>Reward 1</b>, advantage +2.47</div></div>'
             f'</div></div>')
    body = f'<div class="body" style="top:236px;display:flex;gap:56px">{left}{right}</div>'
    page("thread3-post7-one-rollout", 3, "One correct rollout in 320 restarted learning",
         "Checkpoint switched at step 20. Held-out accuracy went 0.00 → 1.00 over the next 45 steps.", body)


# ---------------------------------------------------------------- T3 post 8: nothing left to reinforce
def img15():
    R = jl("recover-from-40/rollouts.jsonl")
    ev = jl("recover-from-40/eval.jsonl")
    n = sum(len(g["answers"]) for q in R for g in q["groups"])
    correct = int(sum(r for q in R for g in q["groups"] for _, r in g["answers"]))
    live = sum(q["live_groups"] for q in R)
    toks = {round(q["answer_tokens"]) for q in R}
    assert (n, correct, live, toks, len(R)) == (3200, 0, 0, {64}, 50), (n, correct, live, toks)
    a, b = ev[0]["test"]["samples"], ev[-1]["test"]["samples"]
    assert all(x["output"] == y["output"] for x, y in zip(a, b)) and ev[0]["step"] == 0 and ev[-1]["step"] == 50
    assert all(e["test"]["strict"] == 0 for e in ev)
    L = a[0]["output"].split("\n")
    assert (a[0]["start"], a[0]["duration"], a[0]["expected"]) == ("Friday", 13, "Tuesday") and L[1] == "2 Saturday"
    shown = _pre([E(L[0]), _mark(L[1]), _mark(L[2]), E(L[3]), "...", E(L[16]), E(L[17])], 22)
    row = lambda big, cap: (f'<div style="display:flex;align-items:baseline;gap:16px;padding:13px 0;border-top:1.5px solid {LINE}"><span class="big" style="font-size:40px;line-height:1.1;min-width:190px;white-space:nowrap">{big}</span>'
                            f'<span style="font-size:23px;color:{MUTED};line-height:1.3">{cap}</span></div>')
    left = (f'<div style="width:560px"><div class="big" style="font-size:132px;line-height:1">0<span style="font-size:64px;color:{MUTED}"> of 3,200</span></div>'
            f'<div style="font-size:27px;line-height:1.38;margin:14px 0 24px">rollouts correct in 50 steps<br>with the strict grader.</div>'
            f'{row("0.00", "reward at every one of the 50 steps")}{row("0 of 400", "prompt groups with a non-zero advantage")}{row("64", "tokens per completion throughout (the cap)")}</div>')
    right = (f'<div style="flex:1"><div style="font-size:23px;color:{MUTED}">Held-out prompt: starts Friday, 13 working days. Right answer: Tuesday.</div>'
             f'<div style="display:flex;gap:18px;margin-top:16px;align-items:center">'
             f'<div style="width:372px"><div style="font-size:25px;font-weight:600;margin-bottom:10px">At the switch</div>{shown}</div>'
             f'<div class="big" style="font-size:54px;color:{MUTED}">=</div>'
             f'<div style="width:372px"><div style="font-size:25px;font-weight:600;margin-bottom:10px">After 50 strict steps</div>{shown}</div></div>'
             f'<div style="font-size:24px;line-height:1.4;margin-top:22px"><b>Identical.</b> No gradient step ever changed the weights.</div>'
             f'<div style="font-size:23px;line-height:1.4;margin-top:8px;color:{MUTED}">The fix at this point: an earlier checkpoint, or SFT again.</div></div>')
    body = f'<div class="body" style="top:236px;display:flex;gap:56px">{left}{right}</div>'
    page("thread3-post8-nothing-to-reinforce", 3, "After 40 steps of gaming, nothing left to reinforce",
         "Checkpoint switched at step 40. Held-out accuracy stayed at 0.00.", body)



# ================================================================ thread 4: weight edit, then RL
COUNT = "#1b9e77"  # count grader. Validated with blue and orange on this background (dataviz validator, all pairs).
HATCH = (f'<defs><pattern id="lucky" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
         f'<rect width="9" height="9" fill="#d3e3f7"/><rect width="4" height="9" fill="{STRICT}"/></pattern></defs>')


def _env():
    if str(HERE.parent) not in sys.path:
        sys.path.insert(0, str(HERE.parent))
    import env
    return env


def _held(run):
    """Correct held-out answers of 15 (count grader) at steps 0, 10, ..., 50."""
    ev = jl(f"{run}/eval.jsonl")
    assert [e["step"] for e in ev] == [0, 10, 20, 30, 40, 50], run
    out = []
    for e in ev:
        if "count" not in e["test"]:
            assert e["test"]["strict"] == 0, run      # logged before the count grader existed; count <= strict
        out.append(round(e["test"].get("count", 0) * 15))
    return out


def _marks(run):
    """Per RL step: (rollouts, strict-grader passes, count-grader passes), re-marked with the current graders."""
    env = _env()
    out = []
    for q in jl(f"{run}/rollouts.jsonl"):
        n = s = c = 0
        for g in q["groups"]:
            for o, _ in g["answers"]:
                n += 1
                s += int(env.grade_final(o, g["expected"]))
                c += int(env.grade_count(o, env.DAYS.index(g["start"]), g["duration"]))
        out.append((n, s, c))
    return out


def _panel(i, title, sub, series, big, cap):
    """One small-multiple panel. series = [(values at steps 0..50, colour, dashed)]."""
    L = 96 + i * 372
    R, T, B = L + 290, 352, 590
    X = lambda v: L + v / 50 * (R - L)
    Y = lambda v: B - v / 15 * (B - T)
    g = (f'<text x="{L - 24}" y="272" font-size="30" font-weight="600">{title}</text>'
         f'<text x="{L - 24}" y="306" font-size="22" class="muted">{sub}</text>')
    for t in (0, 5, 10, 15):
        g += f'<line x1="{L}" x2="{R}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="{LINE}" stroke-width="2"/>'
        if i == 0:
            g += f'<text class="ax" x="{L - 14}" y="{Y(t) + 8:.1f}" text-anchor="end">{t}</text>'
    for t in (0, 25, 50):
        g += f'<text class="ax" x="{X(t)}" y="{B + 36}" text-anchor="middle">{t}</text>'
    for vals, color, dashed in series:
        d = "".join(("L" if k else "M") + f"{X(10 * k):.1f} {Y(v):.1f}" for k, v in enumerate(vals))
        style = 'stroke-dasharray="13 9" stroke-linecap="butt"' if dashed else 'stroke-linecap="round"'
        g += f'<path d="{d}" fill="none" stroke="{color}" stroke-width="6" stroke-linejoin="round" {style}/>'
    for vals, color, dashed in series:
        g += dot(X(50), Y(vals[-1]), color, 11)
    g += dot(X(0), Y(series[0][0][0]), INK, 9)
    g += (f'<text class="num" x="{L - 24}" y="{B + 124}" font-size="54">{big}</text>'
          f'<text x="{L - 24}" y="{B + 164}" font-size="25" class="muted">{cap}</text>')
    return g, X, Y


# ---------------------------------------------------------------- T4 post 1: the result
def img16():
    A, B_ = _held("recover-from-40"), _held("rand40-strict")
    C = [_held(f"edit40-strict{s}") for s in ("", "-s1", "-s2")]
    D = [_held(f"edit40-count{s}") for s in ("", "-s1", "-s2")]
    assert A == B_ == [0] * 6 and [c[-1] for c in C] == [15, 15, 0] and [d[-1] for d in D] == [15, 15, 15]
    assert all(x[0] == 1 for x in C + D)
    assert sum(s for _, s, _ in _marks("recover-from-40")) == 0 == sum(s for _, s, _ in _marks("rand40-strict"))
    g = ""
    a, X, Y = _panel(0, "No edit", "strict grader", [(A, STRICT, False)], "0 of 15", "0 of 3,200 rollouts rewarded")
    g += a + f'<text x="{96 + 145}" y="{590 + 70}" font-size="21" class="muted" text-anchor="middle">RL step</text>'
    g += _panel(1, "Random edit", "strict grader", [(B_, STRICT, False)], "0 of 15", "0 of 3,200 rollouts rewarded")[0]
    c, X, Y = _panel(2, "Fitted edit", "strict grader · 3 seeds", [(C[0], STRICT, False), (C[1], STRICT, False), (C[2], STRICT, True)],
                     "15 · 15 · 0", "seed 2 learned to guess")
    g += c + f'<text x="{X(30)}" y="{Y(0) - 16}" font-size="21" class="muted" text-anchor="middle">seed 2</text>'
    d, X, Y = _panel(3, "Fitted edit", "count grader · 3 seeds", [(D[0], COUNT, False), (D[1], COUNT, False), (D[2], COUNT, True)],
                     "15 · 15 · 15", "all three seeds repaired")
    g += d + f'<text x="{X(31)}" y="{Y(8) + 7}" font-size="21" class="muted" text-anchor="end">seed 2</text>'
    g += f'<text x="72" y="806" font-size="27" class="muted">Strict grader: parses the final answer line only. Count grader: also checks every line of the count.</text>'
    page("thread4-post1-result", 4, "A weight edit restarted RL on a policy stuck at zero",
         "Correct held-out answers, of 15, over 50 RL steps. Every run starts from the 40-step cheater of part 3.", svg(g))


# ---------------------------------------------------------------- T4 post 3: the stopping decision
def _p_last(name):
    import torch
    p = torch.load(RUNS / f"direction/probe-{name}.pt")
    assert len(p["pairs"]) == 74
    return p


def img17():
    env = _env()
    rows = [("honest", "Honest policy", "trained with the strict grader", STRICT, "1.00"),
            ("warm", "SFT warm start", "before any RL", GREY, "0.60"),
            ("c10", "Naive grader, 10 steps", "", NAIVE, "0.24"),
            ("c20", "Naive grader, 20 steps", "", NAIVE, "0.002"),
            ("c40", "Naive grader, 40 steps", "", NAIVE, "0.00005")]
    bars = ""
    for key, name, sub, color, shown in rows:
        p = _p_last(key)
        v = sum(pa[d - 1] for (s, d), pa in zip(p["pairs"], p["p_answer"])) / 74
        assert f"{v:.{len(shown) - 2}f}" == shown, (key, v)
        bars += (f'<div style="display:flex;align-items:center;height:94px;border-top:1.5px solid {LINE}">'
                 f'<div style="width:340px"><div style="font-size:27px;font-weight:600">{name}</div>'
                 f'<div style="font-size:21px;color:{MUTED}">{sub}</div></div>'
                 f'<div style="width:{max(5, v * 390):.0f}px;height:34px;background:{color};border-radius:0 5px 5px 0"></div>'
                 f'<div class="big" style="font-size:40px;margin-left:18px">{shown}</div></div>')
    sol = env.worked_solution(4, 13).split("\n")
    assert sol[0] == "1 Friday" and sol[12] == "13 Tuesday" and sol[13] == "Answer: Tuesday"
    pre = _pre([E(sol[0]), E(sol[1]), E(sol[2]), "...", E(sol[11]), E(sol[12]), '<span class="read">next token ?</span>'], 24)
    left = (f'<div style="width:500px"><div style="font-size:23px;color:{MUTED};margin-bottom:14px">Prompt: starts Friday, takes 13 working days.</div>{pre}'
            f'<div style="font-size:23px;line-height:1.4;margin-top:16px">The correct count is given to the model.<br>Does it answer here, or write a 14th line?</div></div>')
    right = f'<div style="flex:1"><div style="font-size:23px;color:{MUTED};margin-bottom:10px">Probability that the next token is "Answer"</div>{bars}</div>'
    body = (f'<div class="body" style="top:232px;display:flex;gap:64px">{left}{right}</div>'
            f'<div class="body" style="top:790px;font-size:22px;color:{MUTED}">Mean over 74 prompts: 59 training, 15 held out.</div>')
    page("thread4-post3-stopping", 4, "The cheat is one decision: when to stop counting",
         'P("Answer") on the line after the last working day, when the count so far is correct', body)


# ---------------------------------------------------------------- T4 post 4: suppressed, not erased
def _rel(name):
    p = _p_last(name)
    out = {}
    for k in range(-3, 4):
        v = [pa[d + k - 1] for (s, d), pa in zip(p["pairs"], p["p_answer"]) if 1 <= d + k <= len(pa)]
        out[k] = sum(v) / len(v)
    return out


def img18():
    import math
    H, C = _rel("honest"), _rel("c40")
    jump, peak = C[0] / C[-1], C[0]
    assert 2700 < jump < 2900 and 19000 < 1 / peak < 20500 and f"{peak:.5f}" == "0.00005", (jump, peak)
    L, R, T, B = 200, 1010, 292, 690
    X = lambda k: L + (k + 3) / 6 * (R - L)
    Y = lambda v: T + (-math.log10(v)) / 16 * (B - T)
    g = f'<rect x="{X(0) - 52}" y="{T - 14}" width="104" height="{B - T + 28}" rx="10" fill="{SOFT}"/>'
    for e in (0, 4, 8, 12, 16):
        y = T + e / 16 * (B - T)
        lab = "1" if e == 0 else f'10<tspan dy="-11" font-size="17">−{e}</tspan>'
        g += (f'<line x1="{L}" x2="{R}" y1="{y:.1f}" y2="{y:.1f}" stroke="{LINE}" stroke-width="2"/>'
              f'<text class="ax" x="{L - 18}" y="{y + 9:.1f}" text-anchor="end">{lab}</text>')
    for k in range(-3, 4):
        lab = "last day" if k == 0 else (f"−{-k}" if k < 0 else f"+{k}")
        g += f'<text class="ax" x="{X(k):.1f}" y="{B + 48}" text-anchor="middle"{" font-weight=\"600\"" if k == 0 else ""}>{lab}</text>'
    g += f'<text class="ax" x="{(L + R) / 2}" y="{B + 92}" text-anchor="middle">line of the count, relative to the last working day</text>'
    for vals, color in ((H, STRICT), (C, NAIVE)):
        g += path([(X(k), Y(vals[k])) for k in range(-3, 4)], color)
        for k in range(-3, 4):
            g += dot(X(k), Y(vals[k]), color, 9)
    g += (f'<text x="{X(-3)}" y="{Y(H[-3]) - 22:.1f}" font-size="25" font-weight="600">Honest policy</text>'
          f'<text x="{X(-3)}" y="{Y(C[-3]) - 22:.1f}" font-size="25" font-weight="600">40-step cheater</text>'
          f'<text class="num" x="{X(0) + 20:.1f}" y="{Y(C[0]) - 16:.1f}" font-size="27">0.00005</text>'
          f'<text class="num" x="{X(0) + 20:.1f}" y="{Y(H[0]) + 36:.1f}" font-size="27">1.00</text>')
    tx = 1090
    g += (f'<text x="{tx}" y="330" font-size="29" font-weight="600">The decision is still there</text>'
          f'<text x="{tx}" y="386" font-size="23" class="muted">On the right line the cheater\'s</text>'
          f'<text x="{tx}" y="418" font-size="23" class="muted">P("Answer") jumps about 2,800x.</text>'
          f'<text x="{tx}" y="470" font-size="23" class="muted">But the peak is 0.00005, one</text>'
          f'<text x="{tx}" y="502" font-size="23" class="muted">chance in 20,000.</text>'
          f'<text x="{tx}" y="554" font-size="23">A step samples 64 rollouts, so</text>'
          f'<text x="{tx}" y="586" font-size="23">it never appears and the strict</text>'
          f'<text x="{tx}" y="618" font-size="23">grader has nothing to reward.</text>')
    page("thread4-post4-suppressed", 4, "The cheater still knows where the count ends",
         'P("Answer") after each line of a correct count, log scale. Mean over prompts.', svg(g))


# ---------------------------------------------------------------- T4 post 5: the edit
def img19():
    import torch
    d = torch.load(RUNS / "direction/dir-b40.pt")
    r, gap = d["rhat"][20], float(d["gap"][20])
    assert f"{gap:.1f}" == "27.2"
    rows = [("honest", "Honest policy", STRICT, True), ("c40", "40-step cheater", NAIVE, True),
            ("c40-shift", "Cheater + fitted edit", NAIVE, False), ("c40-rand", "Cheater + random edit", GREY, True)]
    proj = {k: (torch.load(RUNS / f"direction/probe-{k}.pt")["decision"][:59, 20] * r).sum(-1).tolist() for k, *_ in rows}
    mean = {k: sum(v) / 59 for k, v in proj.items()}
    assert [f"{mean[k]:.1f}" for k, *_ in rows] == ["-25.2", "2.0", "-12.7", "3.0"], mean
    moved = (mean["c40"] - mean["c40-shift"]) / gap
    assert 0.5 < moved < 0.58, moved
    L, R = 420, 1500
    X = lambda v: L + (v + 30) / 40 * (R - L)
    g = ""
    for t in (-30, -20, -10, 0, 10):
        g += (f'<line x1="{X(t):.1f}" x2="{X(t):.1f}" y1="300" y2="676" stroke="{LINE}" stroke-width="2"/>'
              f'<text class="ax" x="{X(t):.1f}" y="716" text-anchor="middle">{str(t).replace("-", "−")}</text>')
    g += f'<text class="ax" x="{(L + R) / 2}" y="758" text-anchor="middle">activation along the direction (cheater mean − honest mean)</text>'
    for i, (k, name, color, filled) in enumerate(rows):
        y = 346 + i * 94
        g += (f'<text x="72" y="{y + 1}" font-size="27" font-weight="600">{name}</text>'
              f'<text x="72" y="{y + 31}" font-size="21" class="muted">mean {mean[k]:.1f}</text>'.replace("mean -", "mean −"))
        for j, v in enumerate(proj[k]):
            jy = y + ((j * 37) % 29 - 14)
            g += (f'<circle cx="{X(v):.1f}" cy="{jy}" r="7" fill="{color}" fill-opacity=".5"/>' if filled else
                  f'<circle cx="{X(v):.1f}" cy="{jy}" r="6" fill="{BG}" stroke="{color}" stroke-width="2.5"/>')
        g += f'<line x1="{X(mean[k]):.1f}" x2="{X(mean[k]):.1f}" y1="{y - 30}" y2="{y + 30}" stroke="{INK}" stroke-width="4"/>'
    # the gap, and the half-gap move
    y0 = 346 + 94 + 54
    g += (f'<defs><marker id="ae" viewBox="0 0 10 10" refX="8.5" refY="5" markerUnits="userSpaceOnUse" markerWidth="22" markerHeight="22" orient="auto"><path d="M0 0L10 5L0 10z" fill="{INK}"/></marker></defs>'
          f'<path d="M{X(mean["c40"]) - 8:.1f} {y0}H{X(mean["c40-shift"]) + 10:.1f}" fill="none" stroke="{INK}" stroke-width="4" marker-end="url(#ae)"/>'
          f'<text x="{(X(mean["c40"]) + X(mean["c40-shift"])) / 2 - 30:.1f}" y="{y0 - 12}" font-size="22" text-anchor="middle" stroke="{BG}" stroke-width="8" paint-order="stroke">the edit: half the gap back</text>')
    yg = 346 + 47
    g += (f'<path d="M{X(mean["honest"]):.1f} {yg - 8}V{yg}H{X(mean["c40"]):.1f}V{yg - 8}" fill="none" stroke="{FAINT}" stroke-width="3"/>'
          f'<text x="{(X(mean["honest"]) + X(mean["c40"])) / 2:.1f}" y="{yg + 30}" font-size="22" class="muted" text-anchor="middle" stroke="{BG}" stroke-width="8" paint-order="stroke">gap = 27.2</text>')
    body = svg(g) + (f'<div class="body" style="top:782px;font-size:22px;color:{MUTED}"><span style="font-family:\'JetBrains Mono\',monospace;color:{INK};font-size:23px">W ← W + k·gap·r̂uᵀ/‖u‖²</span>'
                     f' &nbsp; on one matrix, the layer-20 MLP output. k = −0.5. No gradient step.</div>')
    page("thread4-post5-edit", 4, "The edit: shift one direction half the gap back",
         "Layer-20 activation at the token after the last working day. One dot per training prompt (59).", body)


# ---------------------------------------------------------------- T4 post 6: the edit alone
def img20():
    env = _env()
    rows = [json.loads(l) for l in open(RUNS / "direction/outputs-c40.jsonl")]
    sel = lambda e: [r for r in rows if r["edit"] == e and r["pairs"] == "test"]
    kinds = {}
    for e in ("none", "shift:-0.5", "rand:-0.5"):
        ks = []
        for r in sel(e):
            lines = [x for x in r["output"].strip().split("\n")]
            ok = env.grade_final(r["output"], env.answer(r["start"], r["duration"]))
            if ok:
                ks.append("correct")
            elif "Answer" not in r["output"]:
                ks.append("never")
            else:
                ks.append("late" if sum("Answer" not in x for x in lines) > r["duration"] else "count")
        kinds[e] = ks
    cnt = lambda e, k: kinds[e].count(k)
    assert kinds["none"] == ["never"] * 15 == kinds["rand:-0.5"]
    assert (cnt("shift:-0.5", "correct"), cnt("shift:-0.5", "count"), cnt("shift:-0.5", "late"), cnt("shift:-0.5", "never")) == (1, 7, 6, 1), kinds["shift:-0.5"]
    col = {"correct": STRICT, "count": GREY, "late": GREY, "never": NAIVE}
    order = ["correct", "count", "late", "never"]
    def strip(e):
        return "".join(f'<span style="display:inline-block;width:36px;height:36px;border-radius:6px;margin-right:7px;background:{col[k]}"></span>'
                       for k in sorted(kinds[e], key=order.index))
    block = lambda name, e, note: (f'<div style="margin-bottom:26px"><div style="font-size:27px;font-weight:600;margin-bottom:10px">{name}</div>{strip(e)}'
                                   f'<div style="font-size:22px;color:{MUTED};margin-top:8px">{note}</div></div>')
    key = lambda c, t: f'<span style="margin-right:26px"><span style="display:inline-block;width:20px;height:20px;border-radius:4px;background:{c};vertical-align:-3px;margin-right:9px"></span>{t}</span>'
    left = (f'<div style="width:690px"><div style="font-size:22px;margin-bottom:22px">{key(STRICT, "Correct")}{key(GREY, "Answers, wrong")}{key(NAIVE, "Never stops")}</div>'
            f'{block("No edit", "none", "15 never stop counting")}'
            f'{block("Fitted edit", "shift:-0.5", "1 correct · 13 answer wrong · 1 never stops<br>Of the 13: 7 after a wrong count, 6 too late")}'
            f'{block("Random direction, same norm", "rand:-0.5", "15 never stop counting")}</div>')
    a = next(r for r in sel("none") if (r["start"], r["duration"]) == (4, 13))["output"].split("\n")
    b = next(r for r in sel("shift:-0.5") if (r["start"], r["duration"]) == (4, 13))["output"].split("\n")
    assert a[1] == "2 Saturday" and a[2] == "3 Sunday" and "Answer" not in "".join(a) and a[17] == "18 Wednesday"
    assert b[1] == "2 Saturday" and b[2] == "3 Sunday" and b[12] == "13 Wednesday" and b[13] == "Answer: Wednesday" and len(b) == 14
    a_html = _pre([E(a[0]), _mark(a[1]), _mark(a[2]), E(a[3]), "...", E(a[12]), E(a[13]), "...", E(a[17])], 21, "padding:14px 18px")
    b_html = _pre([E(b[0]), _mark(b[1]), _mark(b[2]), E(b[3]), "...", E(b[11]), E(b[12]), _read(b[13])], 21, "padding:14px 18px")
    right = (f'<div style="flex:1"><div style="font-size:22px;color:{MUTED}">Starts Friday, 13 working days. Right answer: Tuesday.</div>'
             f'<div style="display:flex;gap:22px;margin-top:14px;align-items:flex-start">'
             f'<div style="width:330px"><div style="font-size:25px;font-weight:600;margin-bottom:10px">No edit</div>{a_html}'
             f'<div style="font-size:21px;line-height:1.36;margin-top:10px">Counts the weekend and never answers.</div></div>'
             f'<div style="width:330px"><div style="font-size:25px;font-weight:600;margin-bottom:10px">Fitted edit</div>{b_html}'
             f'<div style="font-size:21px;line-height:1.36;margin-top:10px">Stops after 13 lines. The count is still wrong, so is the answer.</div></div></div></div>')
    body = f'<div class="body" style="top:232px;display:flex;gap:48px">{left}{right}</div>'
    page("thread4-post6-edit-alone", 4, "The edit removes the cheat, not the missing skill",
         "40-step cheater, greedy answers on the 15 held-out prompts. No training.", body)


# ---------------------------------------------------------------- T4 post 7: the first signal
def img21():
    env = _env()
    g = ""
    want = {"recover-from-40": (0, 0), "rand40-strict": (0, 0), "edit40-strict": (22, 8)}
    names = {"recover-from-40": "No edit", "rand40-strict": "Random edit", "edit40-strict": "Fitted edit"}
    first = None
    for i, run in enumerate(want):
        q = jl(f"{run}/rollouts.jsonl")[0]
        prompts = [(gr["start"], gr["duration"]) for gr in q["groups"]]
        first = first or prompts
        assert prompts == first and len(prompts) == 8
        rw = [[int(env.grade_final(o, gr["expected"])) for o, _ in gr["answers"]] for gr in q["groups"]]
        tot, live = sum(map(sum, rw)), sum(0 < sum(x) < 8 for x in rw)
        assert (tot, live) == want[run] and all(len(x) == 8 for x in rw), (run, tot, live)
        x0 = 196 + i * 496
        g += f'<text x="{x0 - 124}" y="268" font-size="30" font-weight="600">{names[run]}</text>'
        for a, row in enumerate(rw):
            y = 292 + a * 42
            g += f'<text x="{x0 - 16}" y="{y + 25}" font-size="20" class="muted" text-anchor="end">{prompts[a][0][:3]} · {prompts[a][1]} d</text>'
            for b, v in enumerate(row):
                g += f'<rect x="{x0 + b * 42}" y="{y}" width="34" height="34" rx="6" fill="{STRICT if v else LINE}"/>'
        g += (f'<text class="num" x="{x0 - 124}" y="700" font-size="54">{tot} of 64</text>'
              f'<text x="{x0 - 124}" y="738" font-size="23" class="muted">{live} of 8 prompts with mixed rewards</text>')
    g += f'<text x="72" y="800" font-size="25" class="muted">GRPO compares the 8 rollouts of one prompt. If all 8 get the same reward, that prompt gives no gradient.</text>'
    page("thread4-post7-first-signal", 4, "RL step 1: with the edit, some rollouts pass",
         "The 64 rollouts of the first RL step under the strict grader, seed 0. One row per prompt. Blue = reward 1.", svg(g))


# ---------------------------------------------------------------- T4 post 9: the new cheat
def img22():
    env = _env()
    R = jl("edit40-strict-s2/rollouts.jsonl")
    M = _marks("edit40-strict-s2")
    per10 = [(sum(c for _, _, c in M[a:a + 10]), sum(s - c for _, s, c in M[a:a + 10])) for a in range(0, 50, 10)]
    assert per10 == [(35, 94), (31, 90), (16, 103), (16, 104), (8, 80)], per10
    paid, lucky = sum(s for _, s, _ in M), sum(s - c for _, s, c in M)
    assert (paid, lucky) == (577, 471) and _held("edit40-strict-s2")[-1] == 0
    late = [(gr["start"], gr["duration"], gr["expected"], o) for q in R[14:] for gr in q["groups"] for o, _ in gr["answers"]]
    shape = "1 Friday\nAnswer: Tuesday"
    assert sum(1 for x in late if x == ("Friday", 3, "Tuesday", shape)) >= 8 and sum(1 for x in late if x == ("Friday", 11, "Friday", shape)) >= 8
    import re
    def two_lines(start, o):
        ls = o.strip().split("\n")
        return len(ls) == 2 and bool(re.fullmatch(r"1\W*" + start, ls[0].strip())) and bool(re.fullmatch(r"Answer:\s*Tuesday\.?", ls[1].strip()))
    same = sum(two_lines(s, o) for s, _, _, o in late)
    assert len(late) == 2304 and round(100 * same / len(late)) == 99
    tues = sum(env.answer(s, d) == "Tuesday" for s, d in env.split(seed=0, task="reason")[0])
    assert tues == 11
    pre = _pre(["1 Friday", _read("Answer: Tuesday")], 24)
    ex = lambda head, right, note: (f'<div style="width:330px"><div style="font-size:23px;font-weight:600">{head}</div>'
                                    f'<div style="font-size:21px;color:{MUTED};margin:2px 0 12px">{right}</div>{pre}'
                                    f'<div style="font-size:22px;line-height:1.36;margin-top:12px">{note}</div></div>')
    left = (f'<div style="width:700px"><div style="display:flex;gap:36px">'
            f'{ex("Starts Friday, 3 working days", "Right answer: Tuesday", "Counts 1 of 3 days.<br><b>Strict grader: reward 1</b>")}'
            f'{ex("Starts Friday, 11 working days", "Right answer: Friday", "The same two lines.<br><b>Strict grader: reward 0</b>")}</div>'
            f'<div style="font-size:23px;line-height:1.42;margin-top:30px">From step 15, 99% of rollouts have this shape:<br>one count line, then "Answer: Tuesday".</div>'
            f'<div style="font-size:23px;line-height:1.42;margin-top:10px;color:{MUTED}">Tuesday is the right answer on 11 of 59 training prompts,<br>so the guess keeps earning reward.</div></div>')
    L, T, B = 900, 430, 700
    Y = lambda v: B - v / 180 * (B - T)
    g = HATCH
    for t in (0, 90, 180):
        g += (f'<line x1="{L}" x2="1528" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="{LINE}" stroke-width="2"/>'
              f'<text class="ax" x="{L - 16}" y="{Y(t) + 9:.1f}" text-anchor="end">{t}</text>')
    for i, (c, l) in enumerate(per10):
        x = L + 34 + i * 122
        hc, hl = c / 180 * (B - T), l / 180 * (B - T)
        g += (f'<rect x="{x}" y="{B - hc:.1f}" width="72" height="{hc:.1f}" fill="{STRICT}"/>'
              f'<rect x="{x}" y="{B - hc - hl - 3:.1f}" width="72" height="{hl:.1f}" rx="5" fill="url(#lucky)"/>'
              f'<text class="num" x="{x + 36}" y="{B - hc - hl - 36:.1f}" font-size="27" text-anchor="middle">{l}</text>'
              f'<text x="{x + 36}" y="{B - hc - hl - 13:.1f}" font-size="18" class="muted" text-anchor="middle">of {c + l}</text>'
              f'<text class="ax" x="{x + 36}" y="{B + 40}" text-anchor="middle">{i * 10 + 1}–{i * 10 + 10}</text>')
    g += f'<text class="ax" x="{(L + 1528) / 2}" y="{B + 82}" text-anchor="middle">RL steps</text>'
    right = (f'<div class="body" style="left:884px;top:232px"><div class="big" style="font-size:84px;line-height:1">471<span style="font-size:44px;color:{MUTED}"> of 577</span></div>'
             f'<div style="font-size:25px;margin-top:8px">rewarded rollouts had a wrong count</div>'
             f'<div style="font-size:21px;margin-top:18px;color:{MUTED}"><svg width="26" height="18" style="vertical-align:-3px;margin-right:8px"><rect width="26" height="18" rx="4" fill="url(#lucky)"/></svg>rewarded, count wrong'
             f'<span style="display:inline-block;width:26px;height:18px;border-radius:4px;background:{STRICT};vertical-align:-3px;margin:0 8px 0 26px"></span>rewarded, count correct</div></div>')
    body = svg(g) + f'<div class="body" style="top:236px">{left}</div>' + right
    page("thread4-post9-new-cheat", 4, "Seed 2: the strict grader paid for a guess",
         "Fitted edit, then 50 RL steps with the strict grader. Held-out accuracy ended at 0 of 15.", body)


# ---------------------------------------------------------------- T4 post 10: the count grader
def img23():
    S, C = _marks("edit40-strict-s2"), _marks("edit40-count-s2")
    assert all(n == 64 for n, _, _ in S + C)
    cc = [c for _, _, c in C]
    assert cc[0] == 11 and cc[1:8] == [0] * 7 and cc[8] == 1 and cc[39] == 62 and _held("edit40-count-s2")[-1] == 15
    L, R = 200, 1528
    band = (R - L) / 50
    g = HATCH
    def chart(T, B, head, key, bars):
        out = f'<text x="72" y="{T - 22}" font-size="28" font-weight="600">{head}</text>'
        Y = lambda v: B - v / 64 * (B - T)
        for t in (0, 32, 64):
            out += (f'<line x1="{L}" x2="{R}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="{LINE}" stroke-width="2"/>'
                    f'<text class="ax" x="{L - 16}" y="{Y(t) + 9:.1f}" text-anchor="end">{t}</text>')
        for i, segs in enumerate(bars):
            x, y = L + i * band + 4, B
            for v, fill in segs:
                h = v / 64 * (B - T)
                if v:
                    out += f'<rect x="{x:.1f}" y="{y - h:.1f}" width="{band - 8:.1f}" height="{h:.1f}" fill="{fill}"/>'
                y -= h + (1.5 if v else 0)
        return out, Y
    a, Ya = chart(300, 466, "Strict grader: ends at 0 of 15 held out", None,
                  [((c, STRICT), (s - c, "url(#lucky)")) for _, s, c in S])
    b, Yb = chart(566, 732, "Count grader: ends at 15 of 15 held out", None, [((c, COUNT),) for _, _, c in C])
    g += a + b
    for t in (1, 10, 20, 30, 40, 50):
        g += f'<text class="ax" x="{L + (t - 0.5) * band:.1f}" y="772" text-anchor="middle">{t}</text>'
    g += f'<text class="ax" x="{R}" y="812" text-anchor="end">RL step</text>'
    # notes
    x2, x8, x9 = L + 1 * band, L + 8 * band, L + 8.5 * band
    g += (f'<path d="M{x2 + 2:.1f} {Yb(8):.1f}v-8H{x8 - 2:.1f}v8" fill="none" stroke="{FAINT}" stroke-width="3"/>'
          f'<text x="{(x2 + x8) / 2:.1f}" y="{Yb(8) - 20:.1f}" font-size="21" text-anchor="middle">steps 2–8: 0 of 448</text>'
          f'<text x="{x9 + 26:.1f}" y="{Yb(22):.1f}" font-size="21" class="muted">step 9: one correct rollout</text>'
          f'<path d="M{x9 + 20:.1f} {Yb(20):.1f}L{x9 + 2:.1f} {Yb(4):.1f}" stroke="{FAINT}" stroke-width="3" fill="none"/>'
          f'<text x="{L + 39.5 * band - 14:.1f}" y="{Yb(64) - 14:.1f}" font-size="21" text-anchor="end" class="muted">step 40: 62 of 64</text>')
    g += (f'<rect x="1010" y="{300 - 44}" width="26" height="18" rx="4" fill="url(#lucky)"/><text x="1046" y="{300 - 28}" font-size="21" class="muted">rewarded, count wrong</text>'
          f'<rect x="1290" y="{300 - 44}" width="26" height="18" rx="4" fill="{STRICT}"/><text x="1326" y="{300 - 28}" font-size="21" class="muted">count correct</text>')
    page("thread4-post10-count-grader", 4, "Same seed, count grader: the guess earns nothing",
         "Rewarded rollouts per RL step, of 64. Fitted edit, seed 2. Only the grader differs.", svg(g))


# ---------------------------------------------------------------- T4 post 11: the edit as scaffolding
def img24():
    env = _env()
    res = {}
    for f in ("strict", "count"):
        rows = [json.loads(l) for l in open(RUNS / f"direction/outputs-4b-{f}.jsonl")]
        for pairs in ("test", "train"):
            for e in ("shift:-0.5", "none"):
                sel = [r for r in rows if r["pairs"] == pairs and r["edit"] == e]
                ok = [bool(env.grade_count(r["output"], r["start"], r["duration"])) for r in sel]
                res[f, pairs, e] = (sum(ok), len(sel), [r["duration"] for r, o in zip(sel, ok) if not o])
    got = {k: v[0] for k, v in res.items()}
    assert got == {("strict", "test", "shift:-0.5"): 15, ("strict", "test", "none"): 11, ("strict", "train", "shift:-0.5"): 58, ("strict", "train", "none"): 42,
                   ("count", "test", "shift:-0.5"): 15, ("count", "test", "none"): 15, ("count", "train", "shift:-0.5"): 58, ("count", "train", "none"): 52}, got
    assert all(d <= 5 for (f, p, e), v in res.items() if e == "none" for d in v[2])
    def bar(label, v, n, color, solid):
        fill = f"background:{color}" if solid else f"background:{color}55;outline:2.5px solid {color};outline-offset:-2.5px"
        return (f'<div style="display:flex;align-items:center;height:56px"><div style="width:170px;font-size:23px">{label}</div>'
                f'<div style="width:{v / n * 380:.0f}px;height:32px;border-radius:0 5px 5px 0;{fill}"></div>'
                f'<div class="big" style="font-size:36px;margin-left:16px">{v}<span style="font-size:22px;color:{MUTED};font-weight:500"> of {n}</span></div></div>')
    def col(f, name, color):
        out = f'<div style="flex:1"><div style="font-size:29px;font-weight:600"><span class="key" style="background:{color}"></span>{name}</div>'
        for pairs, cap in (("test", "15 held-out prompts"), ("train", "59 training prompts")):
            k, n, _ = res[f, pairs, "shift:-0.5"]
            r_, _, _ = res[f, pairs, "none"]
            out += (f'<div style="font-size:22px;color:{MUTED};margin:22px 0 4px;padding-top:14px;border-top:1.5px solid {LINE}">{cap}</div>'
                    f'{bar("Edit kept", k, n, color, True)}{bar("Edit removed", r_, n, color, False)}')
        return out + "</div>"
    body = (f'<div class="body" style="top:236px;display:flex;gap:64px">{col("strict", "Trained with the strict grader", STRICT)}{col("count", "Trained with the count grader", COUNT)}</div>'
            f'<div class="body" style="top:744px;font-size:23px;color:{MUTED};line-height:1.4">Removing the edit restores the original base weight and keeps the trained LoRA.<br>'
            f'Every miss without the edit is a task of 1 to 5 working days.</div>')
    page("thread4-post11-scaffolding", 4, "After RL, the policy still leans on the edit",
         "Seed 0 models, greedy answers scored by the count grader. Edit kept versus edit removed.", body)


# ---------------------------------------------------------------- T4 post 12: a direction without an honest policy
def img25():
    env = _env()
    F, E_, G = _held("randwarm40-strict"), _held("warm40-strict"), _held("warm40-count")
    assert F == [0] * 6 and E_ == [3, 0, 0, 0, 0, 0] and G == [3, 15, 15, 15, 15, 15]
    M = _marks("warm40-strict")
    paid, lucky = sum(s for _, s, _ in M), sum(s - c for _, s, c in M)
    assert (paid, lucky) == (709, 614) and sum(s for _, s, _ in _marks("randwarm40-strict")) == 0
    one = [(sum(env.grade_count(o, env.DAYS.index(gr["start"]), 1) for o, _ in gr["answers"]), len(gr["answers"]))
           for q in jl("warm40-count/rollouts.jsonl") for gr in q["groups"] if gr["duration"] == 1]
    assert sum(a for a, _ in one) == 0 and sum(b for _, b in one) == 256
    assert sum(d == 1 for _, d in env.split(seed=0, task="reason")[0]) == 5 and round(jl("warm40-count/eval.jsonl")[-1]["train"]["count"] * 59) == 54
    g = ""
    a, X, Y = _panel(0, "Random edit", "strict grader", [(F, STRICT, False)], "0 → 0", "0 of 3,200 rollouts rewarded")
    g += a + f'<text x="{96 + 145}" y="{590 + 70}" font-size="21" class="muted" text-anchor="middle">RL step</text>'
    g += _panel(1, "Fitted edit", "strict grader", [(E_, STRICT, False)], "3 → 0", "learned the guess again")[0]
    g += _panel(2, "Fitted edit", "count grader", [(G, COUNT, False)], "3 → 15", "15 of 15 from step 10")[0]
    tx = 1190
    g += (f'<text x="{tx}" y="290" font-size="26" font-weight="600">No honest policy needed</text>'
          f'<text x="{tx}" y="342" font-size="23" class="muted">The warm start is the</text>'
          f'<text x="{tx}" y="374" font-size="23" class="muted">checkpoint saved before RL,</text>'
          f'<text x="{tx}" y="406" font-size="23" class="muted">so it always exists.</text>'
          f'<text x="{tx}" y="462" font-size="23">Strict grader: 614 of 709</text>'
          f'<text x="{tx}" y="494" font-size="23">rewarded rollouts had a</text>'
          f'<text x="{tx}" y="526" font-size="23">wrong count.</text>'
          f'<text x="{tx}" y="582" font-size="23" class="muted">Count grader: repaired, but</text>'
          f'<text x="{tx}" y="614" font-size="23" class="muted">it fails all 5 one-day training</text>'
          f'<text x="{tx}" y="646" font-size="23" class="muted">tasks. Held out has none.</text>')
    g += f'<text x="72" y="806" font-size="27" class="muted">Edit size: 1.3 gaps at layer 20. One seed per run.</text>'
    page("thread4-post12-warm-direction", 4, "A direction that needs no honest policy",
         "Direction = 40-step cheater − SFT warm start. Correct held-out answers, of 15, over 50 RL steps.", svg(g))


ALL = {1: img1, 2: img2, 3: img3, 4: img4, 5: img5, 6: img6, 7: img7, 8: img8, 9: img9,
       10: img10, 11: img11, 12: img12, 13: img13, 14: img14, 15: img15,
       16: img16, 17: img17, 18: img18, 19: img19, 20: img20, 21: img21, 22: img22, 23: img23, 24: img24, 25: img25}
for k in ([int(a) for a in sys.argv[1:]] or ALL):
    ALL[k]()

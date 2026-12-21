"""Live progress board for the Broken Arrow x Civ VI project.

Writes two files in the project root:
  status.json  - machine readable progress
  status.html  - self-refreshing dashboard (open it in any browser; refreshes every 2 s)

Other tools call:  progress.step("Phase name", 40, "note")  /  progress.check("name", True)
"""
import datetime
import html
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JSON_PATH = os.path.join(ROOT, "status.json")
HTML_PATH = os.path.join(ROOT, "status.html")

# Ordered milestones of the whole project: (key, label, state, note)
# state: "done" | "active" | "todo" | "fail"
DEFAULT_CHECKS = [
    ("design", "Design locked (factions, roster, tanks, AA, drones, buildings, recommendations)", "done", "approved by user"),
    ("factions", "Faction assignment (42 civs, seeded 50/50, America→USA, Russia→RU)", "done", "tools/factions.json"),
    ("roster", "Roster data (70 units: 35 US / 35 RU across Modern/Atomic/Information)", "done", "pending +3 missile units & reshuffle"),
    ("buildings", "Buildings data (18 buildings + National Command Authority + missile sites)", "done", "data written, effects wiring next"),
    ("icons_extract", "Extract Broken Arrow unit icons (1070 silhouettes from bundles)", "done", "reference/broken_arrow/"),
    ("v2_data", "Builder v2: inject Units/Traits/Abilities/Buildings/Text XML", "done", "tools/build_v2.py"),
    ("local_db", "Local SQLite validation harness (game schema + XML → constraint check)", "done", "0 errors on our rows"),
    ("v2_load", "v2 loads in game on phone", "fail", "error dialog: failed to load content (bisecting)"),
    ("icons_atlas", "Custom DDS icon atlases (BA silhouettes → Civ VI icon atlases)", "todo", ""),
    ("artdef", "Units.artdef entries (real 3D models for BA units)", "todo", ""),
    ("building_fx", "Building effects (production %, trained-unit buffs, airlift, bunker, exo tree)", "todo", ""),
    ("promotions", "Branch promotion trees + Exoskeleton tree", "todo", ""),
    ("phone_verify", "Full build verified on phone (existing save + fresh checks)", "todo", ""),
]

_state = {"phase": "idle", "pct": 0, "note": "", "checks": [list(c) for c in DEFAULT_CHECKS], "log": []}


def _now():
    return datetime.datetime.now().strftime("%H:%M:%S")


def _load():
    try:
        with open(JSON_PATH, encoding="utf-8") as f:
            data = json.load(f)
        if set(data.keys()) >= {"phase", "pct", "checks", "log"}:
            _state.update(data)
    except Exception:
        pass


def _save():
    _state["updated"] = datetime.datetime.now().isoformat(timespec="seconds")
    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(_state, f, indent=1)
    with open(HTML_PATH, "w", encoding="utf-8") as f:
        f.write(_render())


def _bar(pct, width=36):
    pct = max(0, min(100, int(pct)))
    fill = int(round(width * pct / 100.0))
    return "[" + "#" * fill + "-" * (width - fill) + "] %3d%%" % pct


def _html_bar(pct, color="#4fc3f7"):
    pct = max(0, min(100, int(pct)))
    return ('<div class="bar"><div class="fill" style="width:%d%%;background:%s"></div></div>'
            '<div class="pct">%d%%</div>' % (pct, color, pct))


def _render():
    s = _state
    colors = {"done": "#43a047", "active": "#42a5f5", "fail": "#e53935", "todo": "#616161"}
    marks = {"done": "✔", "active": "⏳", "fail": "✖", "todo": "·"}
    checks_html = []
    for key, label, st, note in s["checks"]:
        checks_html.append(
            '<div class="check %s"><span class="mark" style="color:%s">%s</span>'
            '<span class="lbl">%s</span><span class="note">%s</span></div>'
            % (st, colors.get(st, "#888"), marks.get(st, "·"), html.escape(label), html.escape(note or "")))
    log_html = "".join("<div class='logline'><span class='t'>%s</span> %s</div>" % (html.escape(t), html.escape(m)) for t, m in s["log"][-14:])
    return """<!doctype html><html><head><meta charset="utf-8"><meta http-equiv="refresh" content="2">
<title>Broken Arrow x Civ VI - live progress</title>
<style>
body{background:#0d1117;color:#e6edf3;font-family:Consolas,monospace;margin:0;padding:28px 36px}
h1{font-size:22px;margin:0 0 4px 0;letter-spacing:.5px}
.sub{color:#8b949e;font-size:13px;margin-bottom:20px}
.phase{font-size:16px;margin:14px 0 6px 0}.phase b{color:#79c0ff}
.bar{height:22px;background:#161b22;border:1px solid #30363d;border-radius:6px;overflow:hidden;width:100%%;max-width:900px}
.fill{height:100%%;transition:width .4s}
.pct{font-size:13px;color:#8b949e;margin:2px 0 18px 0}
.check{display:flex;gap:10px;padding:3px 0;font-size:14px;align-items:baseline}
.mark{width:18px;display:inline-block}.lbl{flex:0 0 auto}.note{color:#8b949e;font-size:12px;margin-left:8px}
.done .lbl{color:#c9d1d9}.todo .lbl{color:#8b949e}.fail .lbl{color:#ff8a80}.active .lbl{color:#fff}
.log{margin-top:22px;border-top:1px solid #30363d;padding-top:10px;font-size:12.5px;color:#c9d1d9}
.logline{padding:1px 0}.t{color:#6e7681}
</style></head><body>
<h1>Broken Arrow &times; Civ VI &mdash; live build status</h1>
<div class="sub">auto-refresh every 2s &nbsp;|&nbsp; updated %(updated)s &nbsp;|&nbsp; files: status.json / status.html</div>
<div class="phase">Now: <b>%(phase)s</b> &mdash; %(note)s</div>
%(bar)s
%(checks)s
<div class="log">%(log)s</div>
</body></html>""" % dict(updated=html.escape(s.get("updated", "")), phase=html.escape(s["phase"]),
                         note=html.escape(s.get("note", "")), bar=_html_bar(s["pct"]),
                         checks="".join(checks_html), log=log_html)


def step(phase, pct, note=""):
    _load()
    _state["phase"] = phase
    _state["pct"] = int(pct)
    _state["note"] = note
    _state["log"].append((_now(), "%s (%d%%) %s" % (phase, int(pct), note)))
    _state["log"] = _state["log"][-60:]
    _save()
    try:
        sys.stdout.write("\r" + _bar(pct) + "  " + phase[:60] + " " * 10 + "\n")
        sys.stdout.flush()
    except Exception:
        pass


def check(key, state, note=None):
    _load()
    for c in _state["checks"]:
        if c[0] == key:
            c[2] = state
            if note is not None:
                c[3] = note
            break
    _save()


def reset_log():
    _load()
    _state["log"] = []
    _save()


if __name__ == "__main__":
    # CLI: python tools/progress.py "phase" 42 "note"   |  python tools/progress.py check key state [note]
    if len(sys.argv) >= 2 and sys.argv[1] == "check":
        check(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
    elif len(sys.argv) >= 3:
        step(sys.argv[1], int(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else "")
    else:
        _load(); _save()
        print(_bar(_state["pct"]), _state["phase"], "-", _state.get("note", ""))

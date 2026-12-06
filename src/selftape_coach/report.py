"""Write the coach report as JSON, Markdown and one self-contained HTML file."""

from __future__ import annotations

import json
from collections import Counter
from html import escape
from pathlib import Path
from typing import Dict, List

from .analyze import LineResult, Summary, to_dict
from .text import tokens

FLAG_LABEL = {
    "missed": "missed",
    "changed": "changed",
    "late-pickup": "late pickup",
    "skipped-cue": "skipped cue",
    "rushed": "rushed",
    "slow": "slow",
    "long-pause": "long pause",
    "held-beat": "held beat",
}


def _pct(x: float) -> str:
    return "%d%%" % round(x * 100)


def _num(x, fmt="%.1f", none="–") -> str:
    return none if x is None else fmt % x


def _diff_html(r: LineResult) -> str:
    """Page text with dropped words struck; added words appended as <ins>."""
    left = Counter(r.dropped) if r.is_actor else Counter()
    parts = []
    for word in r.text.split():
        toks = tokens(word)
        if toks and all(left[t] > 0 for t in toks):
            for t in toks:
                left[t] -= 1
            parts.append("<del>%s</del>" % escape(word))
        else:
            parts.append(escape(word))
    html = " ".join(parts)
    if r.added and r.is_actor:
        html += ' <span class="said">said: ' + " ".join("<ins>%s</ins>" % escape(a) for a in r.added) + "</span>"
    return html


def _summary_items(s: Summary) -> List[tuple]:
    flagged = sum(v for k, v in s.counts.items() if k != "held-beat")
    return [
        ("Accuracy", _pct(s.accuracy), "of your words as written"),
        ("Median pace", _num(s.median_wpm, "%d") + (" wpm" if s.median_wpm else ""), "word onsets per minute"),
        (
            "Longest pause",
            _num(s.longest_pause, "%.1fs"),
            "before line %d" % (s.longest_pause_line + 1) if s.longest_pause_line is not None else "",
        ),
        ("Flags", str(flagged), "across %d of your lines" % s.actor_lines),
        ("Speaking time", _num(s.speaking_seconds, "%.0fs"), "your lines only"),
    ]


CSS = """
:root{--bg:#fbfaf7;--fg:#1d1b18;--muted:#6b665e;--card:#fff;--line:#e6e1d8;--accent:#9a3b2e;
--warn:#b4621a;--bad:#a12a2a;--ok:#2f6b3a;--ins:#dff1e2;--del:#f6dcdc}
@media (prefers-color-scheme:dark){:root{--bg:#161513;--fg:#ece8e1;--muted:#a39d93;--card:#1f1d1a;
--line:#34302b;--accent:#e08a6f;--warn:#e0a060;--bad:#ef7b7b;--ok:#7cc48a;--ins:#1f3a25;--del:#3e2222}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);
font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
main{max-width:980px;margin:0 auto;padding:28px 16px 60px}
h1{font-size:26px;margin:0 0 4px}h2{font-size:17px;margin:28px 0 10px}
.meta{color:var(--muted);font-size:13px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-top:18px}
.tile{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.tile b{display:block;font-size:22px}.tile span{color:var(--muted);font-size:12px}
ol.notes{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--accent);
border-radius:10px;padding:14px 18px 14px 36px;margin:0}ol.notes li{margin:4px 0}
.src{color:var(--muted);font-size:12px;margin-top:6px}
.scroll{overflow-x:auto}table{width:100%;border-collapse:collapse;background:var(--card);
border:1px solid var(--line);border-radius:10px;font-size:14px}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-size:12px;color:var(--muted);font-weight:600}td.n{white-space:nowrap;font-variant-numeric:tabular-nums}
tr.cue td{color:var(--muted)}del{background:var(--del);text-decoration:line-through}
ins{background:var(--ins);text-decoration:none}.said{font-size:13px}
.flag{display:inline-block;font-size:11px;padding:1px 7px;border-radius:99px;margin:1px 2px 1px 0;
border:1px solid currentColor;white-space:nowrap}
.f-missed,.f-skipped-cue{color:var(--bad)}.f-changed,.f-late-pickup,.f-long-pause{color:var(--warn)}
.f-rushed,.f-slow,.f-held-beat{color:var(--muted)}.okmark{color:var(--ok)}
footer{margin-top:24px;color:var(--muted);font-size:12px}
"""


def _html(meta: dict, results: List[LineResult], s: Summary, notes: List[str], source: str) -> str:
    tiles = "".join(
        '<div class="tile">%s<b>%s</b><span>%s</span></div>' % (escape(a), escape(b), escape(c))
        for a, b, c in _summary_items(s)
    )
    note_li = "".join("<li>%s</li>" % escape(n) for n in notes)
    rows = []
    for r in results:
        flags = "".join('<span class="flag f-%s">%s</span>' % (f, FLAG_LABEL.get(f, f)) for f in r.flags)
        if not flags and r.is_actor:
            flags = '<span class="okmark">✓</span>'
        rows.append(
            '<tr class="%s"><td class="n">%d</td><td>%s</td><td>%s</td><td class="n">%s</td>'
            '<td class="n">%s</td><td class="n">%s</td><td>%s</td></tr>'
            % (
                "actor" if r.is_actor else "cue",
                r.index + 1,
                escape(r.speaker),
                _diff_html(r),
                _pct(r.match),
                _num(r.wpm, "%d"),
                _num(r.pause_before, "%.1fs"),
                flags,
            )
        )
    m = {k: escape(str(v)) for k, v in meta.items()}
    return """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Self-tape notes</title><style>%s</style></head><body><main>
<h1>Self-tape notes: %s</h1>
<div class="meta">%s · sides %s · transcribed with Whisper %s · %s</div>
<div class="tiles">%s</div>
<h2>Notes</h2><ol class="notes">%s</ol><div class="src">Notes written by %s. Numbers come from the transcript, not the model.</div>
<h2>Line by line</h2><div class="scroll"><table>
<thead><tr><th>#</th><th>Speaker</th><th>On the page (struck = not said)</th><th>Match</th><th>WPM</th><th>Pause before</th><th>Flags</th></tr></thead>
<tbody>%s</tbody></table></div>
<footer>Made offline on this machine by selftape-coach. Text and timing only: it cannot judge the performance.</footer>
</main></body></html>
""" % (
        CSS,
        m.get("role", ""),
        m.get("tape", ""),
        m.get("sides", ""),
        m.get("whisper", ""),
        m.get("created", ""),
        tiles,
        note_li,
        escape(source),
        "\n".join(rows),
    )


def _md(meta: dict, results: List[LineResult], s: Summary, notes: List[str], source: str) -> str:
    out = [
        "# Self-tape notes: %s" % meta.get("role", ""),
        "",
        "%s · sides %s · Whisper %s · %s"
        % (meta.get("tape"), meta.get("sides"), meta.get("whisper"), meta.get("created")),
        "",
    ]
    out += ["- **%s:** %s %s" % (a, b, c) for a, b, c in _summary_items(s)]
    out += ["", "## Notes", ""] + ["%d. %s" % (i + 1, n) for i, n in enumerate(notes)]
    out += [
        "",
        "_Notes written by %s._" % source,
        "",
        "## Line by line",
        "",
        "| # | Speaker | Line | Match | WPM | Pause | Flags |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in results:
        text = r.text.replace("|", "\\|")
        if r.is_actor and (r.dropped or r.added):
            text += " (dropped: %s; added: %s)" % (" ".join(r.dropped) or "–", " ".join(r.added) or "–")
        out.append(
            "| %d | %s | %s | %s | %s | %s | %s |"
            % (
                r.index + 1,
                r.speaker,
                text,
                _pct(r.match),
                _num(r.wpm, "%d"),
                _num(r.pause_before, "%.1fs"),
                ", ".join(r.flags),
            )
        )
    return "\n".join(out) + "\n"


def write(
    out_dir: Path, meta: dict, results: List[LineResult], summary: Summary, notes: List[str], notes_source: str
) -> Dict[str, Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    data = dict(to_dict(results, summary), meta=meta, notes=notes, notes_source=notes_source)
    paths = {"json": out_dir / "report.json", "md": out_dir / "report.md", "html": out_dir / "report.html"}
    paths["json"].write_text(json.dumps(data, indent=2))
    paths["md"].write_text(_md(meta, results, summary, notes, notes_source))
    paths["html"].write_text(_html(meta, results, summary, notes, notes_source))
    return paths

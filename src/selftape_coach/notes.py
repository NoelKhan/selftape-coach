"""Acting notes: written by a local model from the findings, or by rules."""

from __future__ import annotations

import re
from typing import List, Optional, Tuple

from .analyze import LineResult, Summary
from .ollama import Client, OllamaError

ORDER = ["missed", "changed", "late-pickup", "skipped-cue", "rushed", "slow", "long-pause", "held-beat"]
_BULLET = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+(.+?)\s*$")

PROMPT_HEAD = """You are a working acting coach giving notes on an audition self-tape.
You only know what the measurements below show: the words said compared with the sides,
speaking pace and pauses. You cannot see the video, so say nothing about emotion,
eye-line, framing or how anything looked.

Write 3 to 5 notes. Each note:
- starts with "- " and names the line it is about ("Line 4: ...")
- says what happened and one concrete thing to try on the next take
- is under 35 words, plain and direct, with no praise or filler.
For a missed or changed line, quote the page text (never what was said) and tell them to say
it exactly as written on the page; never suggest rewriting the script. Put the most important note first: missed or changed lines matter most, then cue pickups,
then pace. Do not invent problems that are not in the findings.
"""


def _fmt_line(r: LineResult) -> str:
    who = "YOU" if r.is_actor else "READER"
    bits = []
    if r.flags:
        bits.append(", ".join(r.flags))
    if r.is_actor and (r.dropped or r.added) and r.said:
        bits.append('you said: "%s"' % r.said)
    if r.wpm is not None and r.is_actor:
        bits.append("%d wpm" % r.wpm)
    if r.pause_before is not None and r.pause_before > 0.5:
        bits.append("pause before %.1fs" % r.pause_before)
    if "held-beat" in r.flags:
        bits.append("held %.1fs after '%s'" % (r.inner_gap, r.inner_gap_after))
    tail = "  [" + "; ".join(bits) + "]" if bits else ""
    return 'Line %d (%s) page: "%s"%s' % (r.index + 1, who, r.text, tail)


def build_prompt(results: List[LineResult], summary: Summary) -> str:
    med = "%d wpm" % summary.median_wpm if summary.median_wpm else "n/a"
    head = "Summary: accuracy %d%% of your words as written; median pace %s; %d of your lines, %d cue lines." % (
        round(summary.accuracy * 100),
        med,
        summary.actor_lines,
        summary.cue_lines,
    )
    if summary.counts:
        head += " Flags: " + ", ".join("%s x%d" % (k, v) for k, v in sorted(summary.counts.items())) + "."
    body = "\n".join(_fmt_line(r) for r in results)
    return "%s\nFindings\n%s\n\nThe scene, line by line:\n%s\n\nNotes:\n" % (PROMPT_HEAD, head, body)


def parse_bullets(reply: str) -> List[str]:
    out = []
    for line in reply.splitlines():
        m = _BULLET.match(line)
        if m:
            out.append(m.group(1).strip())
    return out[:5]


def _rule(r: LineResult, flag: str) -> str:
    n = r.index + 1
    if flag == "missed":
        return 'Line %d was dropped ("%s"). Run the lines once more before the next take.' % (n, r.text)
    if flag == "changed":
        said = (' You said "%s"' % " ".join(r.added)) if r.added else ""
        lost = (' for "%s"' % " ".join(r.dropped)) if r.dropped else ""
        return "Line %d was paraphrased.%s%s. Casting often wants it word-perfect." % (n, said, lost)
    if flag == "late-pickup":
        return "Line %d: you came in %.1fs after the cue. Pick it up sooner unless the pause is a choice." % (
            n,
            r.pause_before,
        )
    if flag == "skipped-cue":
        return "Line %d (the reader's cue) wasn't heard on the tape. Check the reader has it, and don't step on it." % n
    if flag == "rushed":
        return "Line %d ran fast (%d wpm). Let it land; breathe before the key word." % (n, r.wpm)
    if flag == "slow":
        return "Line %d dragged (%d wpm). Keep the thought moving through it." % (n, r.wpm)
    if flag == "long-pause":
        return "Line %d: %.1fs pause before it. Make sure it's a beat you chose, not a search for the line." % (
            n,
            r.pause_before,
        )
    return 'Line %d: you held %.1fs after "%s". Fine if it is a choice; tighten it if not.' % (
        n,
        r.inner_gap,
        r.inner_gap_after,
    )


def rule_notes(results: List[LineResult], summary: Summary) -> List[str]:
    picked = []
    for flag in ORDER:
        for r in results:
            if flag in r.flags and len(picked) < 5:
                picked.append(_rule(r, flag))
    if not picked:
        med = " at about %d wpm" % summary.median_wpm if summary.median_wpm else ""
        picked.append("Clean take on the text: every line as written%s, cues picked up on time." % med)
    return picked


def write_notes(
    results: List[LineResult], summary: Summary, model: str, client: Optional[Client] = None, use_llm: bool = True
) -> Tuple[List[str], str]:
    def fallback(reason: str):
        return rule_notes(results, summary), "rules (%s)" % reason

    if not use_llm:
        return fallback("--no-llm")
    client = client or Client()
    if not client.available():
        return fallback("Ollama not running")
    try:
        tags = client.tags()
        if model not in tags and model + ":latest" not in tags:
            return fallback("model %s not installed" % model)
        reply = client.generate(model, build_prompt(results, summary), {"temperature": 0.3, "num_predict": 400})
    except OllamaError as e:
        return fallback("Ollama error: %s" % str(e)[:80])
    notes = parse_bullets(reply)
    if not notes:
        return fallback("model reply had no notes")
    return notes, "ollama:%s" % model

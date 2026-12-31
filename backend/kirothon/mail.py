"""Feedback email. Everything that comes from a repo or a model is escaped."""

import html

from .config import locale


def feedback(event, team, report):
    """Returns subject, plain text and HTML."""
    words = locale(event.language)["email"]
    name = event.data["event"]["name"]
    names = {c["id"]: event.text(c["name"]) for c in event.rubric}
    subject = words["subject"].format(event=name, team=team)
    intro = words["intro"].format(event=name, team=team)
    text, body = [intro, "", report["headline"]], []
    for key, item in report["scores"].items():
        label = names.get(key, key)
        tips = report["feedback"].get(key, {})
        text += ["", f"{label}: {item['score']}/5"]
        part = f"<h2 style='font-size:18px;margin:28px 0 4px'>{html.escape(label)}: {item['score']}/5</h2>"
        for field in ("did_well", "missing"):
            if tips.get(field):
                text.append(f"{words[field]}: {tips[field]}")
                part += f"<p style='margin:6px 0'><b>{html.escape(words[field])}:</b> {html.escape(tips[field])}</p>"
        steps = [s["step"] for s in tips.get("how_to", [])]
        if steps:
            text += [f"- {s}" for s in steps]
            part += "<ul style='margin:6px 0;padding-left:20px'>" + "".join(f"<li>{html.escape(s)}</li>" for s in steps) + "</ul>"
        body.append(part)
    text += ["", words["note"], event.data["event"]["community"]]
    primary = event.data["theme"]["primary"]
    page = f"""<!doctype html><html lang="{event.language}"><body style="margin:0;background:#f3f7f5">
<div style="max-width:600px;margin:auto;padding:32px 24px;background:#ffffff;color:#10231f;font:16px/1.55 Arial,sans-serif;border-top:12px solid {primary}">
<p>{html.escape(intro)}</p><p style="font-size:20px;line-height:1.35"><b>{html.escape(report["headline"])}</b></p>
{"".join(body)}<p style="margin-top:32px;color:#4a5d58">{html.escape(words["note"])}</p>
<p>{html.escape(event.data["event"]["community"])}</p></div></body></html>"""
    return subject, "\n".join(text), page

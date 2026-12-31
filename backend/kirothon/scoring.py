"""Pure scoring rules. No storage and no AWS here, so every rule is easy to test."""


def total(scores, weights):
    """Turns 1-5 scores into points: score x weight / 5."""
    return round(sum(scores[key] * weight for key, weight in weights.items()) / 5, 1)


def valid_scores(scores, criteria):
    return (
        isinstance(scores, dict)
        and scores.keys() == set(criteria)
        and all(type(v) is int and 1 <= v <= 5 for v in scores.values())
    )


def _sorted(rows, criteria):
    """Highest total first. Ties: rubric order, then the earliest submission."""
    rows.sort(key=lambda r: (-r["total"], [-r["scores"][c] for c in criteria], r["at"]))
    for place, row in enumerate(rows, 1):
        row["place"] = place
    return rows


def ai_ranking(event, submissions, summaries):
    """Ranks teams by the AI scores. A report of an older commit does not count."""
    weights = {k: event.weights[k] for k in event.ai_criteria}
    rows = []
    for team, sub in submissions.items():
        summary = summaries.get(team, {})
        if summary.get("status") != "done" or summary["commit"] != sub["commit"]:
            continue
        if not valid_scores(summary["scores"], weights):
            continue  # the rubric changed after this evaluation
        rows.append({"team": team, "scores": summary["scores"], "at": sub["at"],
                     "total": total(summary["scores"], weights)})
    return _sorted(rows, event.ai_criteria)


def finalists(event, submissions, ranking, swaps):
    """Automatic top N plus the swaps an admin made. Swaps that no longer apply are skipped."""
    if not event.has_first_cut:
        return sorted(submissions, key=lambda t: submissions[t]["at"])
    chosen = [r["team"] for r in ranking[: event.data["finalists"]]]
    for swap in swaps:
        if swap["out"] in chosen and swap["in"] not in chosen and swap["in"] in submissions:
            chosen[chosen.index(swap["out"])] = swap["in"]
    return chosen


def final_ranking(event, chosen, submissions, scores):
    """Averages the jury per criterion, then applies the weights."""
    criteria = list(event.weights)
    rows = []
    for team in chosen:
        sheets = [s["scores"] for s in scores if s["team"] == team and valid_scores(s["scores"], criteria)]
        if sheets:
            mean = {c: sum(s[c] for s in sheets) / len(sheets) for c in criteria}
            rows.append({"team": team, "scores": {c: round(v, 2) for c, v in mean.items()},
                         "judges": len(sheets), "at": submissions[team]["at"],
                         "total": total(mean, event.weights)})
    return _sorted(rows, criteria)

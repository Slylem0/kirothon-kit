import json

import pytest
from conftest import ADMIN, JUDGE, STAFF
from kirothon.api import ROUTES, dispatch
from kirothon.service import ApiError, team_id


def code_of(call, *args, **kwargs):
    with pytest.raises(ApiError) as error:
        call(*args, **kwargs)
    return error.value.code


def full(world, score):
    return dict.fromkeys(world.event.weights, score)


def test_schedule_is_enforced(world):
    world.at("registration_opens", -1)
    assert code_of(world.register, "One") == "registration_not_open"
    world.at("registration_opens")
    code = world.register("One")
    assert code_of(world.submit, "One", code) == "submissions_not_open"
    world.at("registration_closes")
    assert code_of(world.register, "Two") == "registration_closed"
    world.at("submissions_close")
    assert code_of(world.submit, "One", code) == "submissions_closed"


@pytest.mark.parametrize("changes, code", [
    ({"team": "x"}, "team_name_length"), ({"team": "x" * 61}, "team_name_length"), ({"team": None}, "team_name_length"),
    ({"members": []}, "team_size"), ({"members": [{}] * 5}, "team_size"), ({"members": "Ana"}, "team_size"),
    ({"consent": "yes"}, "consent_required"), ({"members": [{"name": "", "email": "a@example.com"}]}, "member_name"),
    ({"members": [{"name": "Ana", "email": "a@b"}]}, "member_email"),
    ({"members": [{"name": "Ana", "email": "a@example.com\nBcc: x@example.com"}]}, "member_email"),
    ({"members": [{"name": "Ana", "email": "a@example.com"}, {"name": "Eva", "email": "A@example.com"}]}, "repeated_email"),
])
def test_bad_registrations(world, changes, code):
    assert code_of(world.register, "Good name", **changes) == code
    assert not world.store.list("TEAM")


def test_names_and_emails_are_unique(world):
    world.register("Río  Claro")
    assert code_of(world.register, "río claro") == "team_taken"
    assert code_of(world.register, "Other", members=[{"name": "Ana", "email": "ANA0@example.com"}]) == "email_taken"
    assert len(world.store.list("TEAM")) == 1


def test_names_in_any_alphabet():
    ids = {team_id(n) for n in ("ありがとう", "Привет", "فريق", "Equipo", "🚀🚀")}
    assert len(ids) == 5
    assert all(i.isascii() and i for i in ids)


def test_bots_get_a_fake_answer(world):
    assert world.register("Spam", website="x")
    assert not world.store.list("TEAM")


def test_the_code_is_never_stored(world):
    code = world.register("One")
    assert code not in json.dumps(world.store.list("TEAM"))
    assert code.replace("-", "") not in json.dumps(world.store.list("TEAM"))


def test_submission(world):
    code = world.register("One")
    world.at("hacking_starts")
    assert code_of(world.submit, "One", "AAAA-AAAA") == "wrong_team_or_code"
    assert code_of(world.submit, "Nobody", code) == "wrong_team_or_code"
    assert code_of(world.submit, "One", code, repo="https://gitlab.com/o/r") == "repo_url"
    assert code_of(world.submit, "One", code, demo="javascript:alert(1)") == "demo_url"
    world.submit("ONE", code.lower().replace("-", " "), repo="github.com/o/r.git/")
    team = team_id("One")
    saved = world.store.get("SUBMISSION", team)
    assert (saved["repo"], world.started) == ("https://github.com/o/r", [team])


def test_resending_keeps_the_time_and_does_not_evaluate_again(world):
    code, team = world.register("One"), team_id("One")
    world.at("hacking_starts")
    world.submit("One", code)
    first = world.store.get("SUBMISSION", team)["at"]
    world.at("hacking_starts", 60)
    world.submit("One", code, notes="new notes")
    assert world.store.get("SUBMISSION", team)["at"] == first
    assert len(world.started) == 1
    for n in range(8):
        world.commit = str(n) * 40
        world.submit("One", code)
    assert len(world.started) == world.event.data["evaluator"]["max_per_team"]
    assert world.store.get("SUMMARY", team)["status"] == "waiting"
    assert world.store.get("SUBMISSION", team)["at"] > first


def test_fake_teams_cannot_spend_more_than_the_event_limit(world):
    world.event.data["evaluator"]["max_total"] = 3
    codes = {f"Fake {n}": world.register(f"Fake {n}") for n in range(5)}
    world.at("hacking_starts")
    by_hand = [world.submit(name, code)["by_hand"] for name, code in codes.items()]
    assert (len(world.started), by_hand) == (3, [False] * 3 + [True] * 2)
    assert len(world.store.list("SUBMISSION")) == 5
    assert world.service.evaluate_team(ADMIN, {})["started"] == 5


def test_a_submission_survives_an_evaluator_error(world):
    def broken(team):
        raise RuntimeError("CodeBuild is down")

    world.service.evaluate = broken
    code = world.register("One")
    world.at("hacking_starts")
    world.submit("One", code)
    assert world.store.get("SUMMARY", team_id("One"))["status"] == "failed"
    world.service.evaluate = world.started.append
    assert world.service.evaluate_team(ADMIN, {}) == {"started": 1}


def test_finalists_and_swaps(judged):
    ids = judged.ids
    assert judged.service.dashboard(ADMIN)["finalists"] == ids[:5]
    judged.service.swap(ADMIN, {"out": ids[4], "in": ids[6]})
    assert judged.service.dashboard(ADMIN)["finalists"] == [*ids[:4], ids[6]]
    assert code_of(judged.service.swap, ADMIN, {"out": ids[4], "in": ids[5]}) == "swap"
    judged.service.swap(ADMIN, {"reset": True})
    assert judged.service.dashboard(ADMIN)["finalists"] == ids[:5]


def test_a_new_commit_leaves_the_ranking_until_it_is_reviewed(judged):
    team = judged.ids[0]
    judged.store.put("SUBMISSION", team, {**judged.store.get("SUBMISSION", team), "commit": "b" * 40})
    assert team not in judged.service.dashboard(ADMIN)["finalists"]
    assert judged.service.evaluate_team(ADMIN, {}) == {"started": 1}


def test_final_and_publication(judged):
    first, second = judged.ids[:2]
    judged.service.score(JUDGE, {"team": first, "scores": full(judged, 3)})
    judged.service.score(ADMIN, {"team": first, "scores": full(judged, 4)})
    judged.service.score(JUDGE, {"team": second, "scores": full(judged, 5)})
    final = judged.service.dashboard(ADMIN)["final"]
    assert [(r["team"], r["total"], r["judges"]) for r in final] == [(second, 100.0, 1), (first, 70.0, 2)]
    assert judged.service.results() == {"published": False}
    judged.service.publish(ADMIN, {"published": True})
    judged.service.score(JUDGE, {"team": second, "scores": full(judged, 1)})
    podium = judged.service.results()["podium"]
    assert [(p["place"], p["team"], p["total"]) for p in podium] == [(1, "Team 1", 100.0), (2, "Team 0", 70.0)]
    assert "example.com" not in json.dumps(judged.service.results())
    judged.service.publish(ADMIN, {"published": False})
    assert judged.service.results() == {"published": False}


@pytest.mark.parametrize("scores", [{}, None, {"solution": 5}])
def test_bad_scores(judged, scores):
    assert code_of(judged.service.score, JUDGE, {"team": judged.ids[0], "scores": scores}) == "scores"
    for bad in (0, 6, 4.5, True, "5"):
        assert code_of(judged.service.score, JUDGE, {"team": judged.ids[0], "scores": full(judged, bad)}) == "scores"
    assert code_of(judged.service.score, JUDGE, {"team": judged.ids[6], "scores": full(judged, 5)}) == "not_finalist"


def test_without_a_first_cut_the_jury_sees_every_team(judged):
    judged.event.data["finalists"] = 0
    assert len(judged.service.dashboard(JUDGE)["finalists"]) == 7


def test_the_jury_sees_no_personal_data_and_no_other_scores(judged):
    judged.service.score(ADMIN, {"team": judged.ids[0], "scores": full(judged, 4)})
    judged.service.score(JUDGE, {"team": judged.ids[0], "scores": full(judged, 5)})
    seen = judged.service.dashboard(JUDGE)
    text = json.dumps(seen)
    assert "ana0@" not in text and "admin@" not in text and "Ana Test" not in text
    assert (seen["ranking"], seen["final"], len(seen["teams"]), len(seen["scores"])) == ([], [], 5, 1)
    assert code_of(judged.service.report, JUDGE, {"team": judged.ids[6]}) == "not_found"
    assert judged.service.dashboard(STAFF)["scores"] == []


def test_permissions(judged):
    """Every private route rejects visitors, and only admins can change the event."""
    for (method, path), (name, private) in ROUTES.items():
        if not private:
            continue
        assert dispatch(judged.service, method, "/api/" + path, "{}", {}, None)[0] == 401
        if name not in ("dashboard", "report"):
            assert dispatch(judged.service, method, "/api/" + path, "{}", {}, STAFF)[0] == 403
        if name not in ("dashboard", "report", "score"):
            assert dispatch(judged.service, method, "/api/" + path, "{}", {}, JUDGE)[0] == 403
        assert dispatch(judged.service, method, "/api/" + path, "{}", {}, {"id": "x", "roles": set()})[0] == 403


def test_bad_requests(world):
    for body in ("no json", "[]", "null", "[" * 5000):
        assert dispatch(world.service, "POST", "/api/register", body, {}, None) == (400, {"error": "bad_request"})
    assert dispatch(world.service, "POST", "/api/register", "x" * 20001, {}, None)[0] == 413
    assert dispatch(world.service, "GET", "/api/nothing", "", {}, None) == (400, {"error": "not_found"})


def test_new_code(world):
    old, team = world.register("One"), team_id("One")
    new = world.service.new_code(ADMIN, {"team": team})["code"]
    world.at("hacking_starts")
    assert code_of(world.submit, "One", old) == "wrong_team_or_code"
    assert world.submit("One", new)


def test_feedback_emails_go_once(judged):
    assert judged.service.send_feedback(ADMIN, {"test": True})["sent"] == 1
    assert judged.mails.pop()[0] == "admin@example.com"
    assert judged.service.send_feedback(ADMIN, {}) == {"sent": 7, "failed": 0, "left": 0}
    assert judged.service.send_feedback(ADMIN, {})["sent"] == 0
    to, subject, text, page = judged.mails[0]
    assert "<script>" not in page and "<b>Good</b>" not in page and "Add <script>" in text
    assert len({m[0] for m in judged.mails}) == 7

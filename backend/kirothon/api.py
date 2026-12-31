"""Maps HTTP routes to the service. Shared by Lambda and the local demo."""

import json

from .service import ApiError

# route -> (service method, needs a signed-in user)
ROUTES = {
    ("POST", "register"): ("register", False),
    ("POST", "submit"): ("submit", False),
    ("GET", "results"): ("results", False),
    ("GET", "staff/dashboard"): ("dashboard", True),
    ("GET", "staff/report"): ("report", True),
    ("POST", "staff/score"): ("score", True),
    ("POST", "staff/evaluate"): ("evaluate_team", True),
    ("POST", "staff/swap"): ("swap", True),
    ("POST", "staff/publish"): ("publish", True),
    ("POST", "staff/code"): ("new_code", True),
    ("POST", "staff/feedback"): ("send_feedback", True),
}


def dispatch(service, method, path, body, query, user):
    """Returns (status, dict)."""
    try:
        name, private = ROUTES[method, path.removeprefix("/api/").strip("/")]
    except KeyError:
        return 400, {"error": "not_found"}
    if private and not user:
        return 401, {"error": "sign_in"}
    try:
        data = query or {}
        if method == "POST":
            if len(body or "") > 20000:
                raise ApiError("bad_request", 413)
            data = json.loads(body or "{}")
        if not isinstance(data, dict):
            raise ApiError("bad_request")
        call = getattr(service, name)
        if name == "results":
            return 200, call()
        if name == "dashboard":
            return 200, call(user)
        return 200, call(user, data) if private else call(data)
    except ApiError as error:
        return error.status, {"error": error.code}
    except (ValueError, RecursionError):
        return 400, {"error": "bad_request"}

"""Finds the latest commit of a public GitHub repo with the Git protocol.

It needs no token and does not use the GitHub API quota.
"""

import re
import urllib.error
import urllib.request

REPO = re.compile(r"https://github\.com/([A-Za-z0-9-]{1,39})/([A-Za-z0-9_.-]{1,100})")


class RepoError(Exception):
    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def clean_url(value):
    """Returns https://github.com/owner/repo, or None if it is not a repo URL."""
    url = value.strip().rstrip("/") if isinstance(value, str) else ""
    url = re.sub(r"^(https?://)?(www\.)?github\.com/", "https://github.com/", url, flags=re.I)
    url = url.removesuffix(".git")
    match = REPO.fullmatch(url)
    return url if match and match[2] not in (".", "..") else None


def latest_commit(url):
    request = urllib.request.Request(  # noqa: S310 (clean_url only allows https://github.com)
        url + ".git/info/refs?service=git-upload-pack", headers={"User-Agent": "git/2.40 kirothon-kit"}
    )
    try:
        with urllib.request.build_opener(_NoRedirect).open(request, timeout=8) as response:
            head = response.read(400)
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise RepoError from error
    match = re.search(rb"([0-9a-f]{40}) HEAD\x00", head)
    if not match:
        raise RepoError  # empty repo
    return match[1].decode()

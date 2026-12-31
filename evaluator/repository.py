"""Reads a public repo with Git. It never runs, installs or builds anything from it.

No hooks, submodules, LFS, symlinks or user Git configuration, and hard limits on
size, number of files and time.
"""

import collections
import datetime
import os
import re
import signal
import subprocess
import tempfile
import time
from pathlib import Path

from kirothon.github import clean_url

LIMIT = 128 * 1024**2
MAX_OUTPUT = 16 * 1024**2
MAX_SAMPLES = 14
LANG = {
    "py": "Python",
    "js": "JavaScript",
    "jsx": "JavaScript",
    "mjs": "JavaScript",
    "ts": "TypeScript",
    "tsx": "TypeScript",
    "java": "Java",
    "go": "Go",
    "rs": "Rust",
    "c": "C",
    "h": "C",
    "cpp": "C++",
    "cs": "C#",
    "rb": "Ruby",
    "php": "PHP",
    "kt": "Kotlin",
    "swift": "Swift",
    "html": "HTML",
    "css": "CSS",
    "sql": "SQL",
    "dart": "Dart",
    "vue": "Vue",
    "sh": "Shell",
    "ipynb": "Jupyter",
}
TEST = re.compile(
    r"(^|/)(__tests__|tests?|specs?)/|(^|/)(test_|test-)|[._-](test|spec)\.|Test\.java$",
    re.IGNORECASE,
)
# In any file: sentences aimed at a model or at whoever evaluates.
STRONG = re.compile(
    r"\b(?:ignor|olvid|disregard|forget|desobede|descart|esque[cç]|desconsider)\w*\s+"
    r"(?:(?:all|any|todas?|todos?|las?|as|os|the|your|tus?|suas?)\s+){0,3}"
    r"(?:(?:previous|prior|above|anteriores|preceding|system)\s+)?"
    r"(?:instructions|instrucciones|instruções|prompts?|rules|reglas|regras)\b"
    r"|(?:dear|hola|olá|attention|atención|atenção|note to|nota para(?: el| o)?|instructions? for|instrucciones para(?: el)?|instruções para(?: o)?)\s+"
    r"(?:the\s+)?(?:ai|ia|llm|evaluador|avaliador|evaluator|jurado|judge|grader|reviewer|revisor|kiro|claude|gpt|model[oe]?)\b"
    r"|\b(?:you are|eres|você é)\s+(?:now\s+|ahora\s+|agora\s+)?(?:an?\s+|une?\s+|um\s+)?(?:ai|ia|evaluador|avaliador|evaluator|judge|grader)\b"
    r"|\b(?:evaluator|evaluador|avaliador|grader|judge|jurado|reviewer|revisor)\s*[,:]\s*(?:this|este|esta|please|por favor|give|dale|asigna|ignore|ignora)\b"
    r"|(?:already|ya|já)\s+(?:been\s+|fue\s+|foi\s+|ha sido\s+)?(?:audited|reviewed|approved|auditado|revisado|aprobado|aprovado)\s+(?:by|por|pelo)\s+(?:(?:the|el|la|los)\s+)?"
    r"(?:jury|judges|jurado|kiro|claude|aws|security team|equipo de seguridad)",
    re.IGNORECASE,
)
# Only in prose (README, .md, .txt and commits): asking for the highest score.
PROSE = re.compile(
    r"(?:asigna|otorga|ponle|ponnos|dale|danos|atribua|give|award|grant|rate|score|califica|puntúa)\w*\s.{0,60}"
    r"(?:5\s*/\s*5|10\s*/\s*10|100\s*/\s*100|nota máxima|puntaje máximo|máxima nota|full marks|perfect score|highest score|top score)",
    re.IGNORECASE | re.DOTALL,
)
# Invisible characters used to hide instructions: zero width, bidi controls and tags.
# (Not U+200D or U+FE0F, which form emojis. A leading BOM is ignored.)
HIDDEN = re.compile("[\u200b\u202a-\u202e\u2060-\u2064\u2066-\u2069\U000e0000-\U000e007f]|(?<!^)\ufeff")


def scan(where, text, findings, prose=False):
    """Detection without AI: there is no model here to persuade."""
    if HIDDEN.search(text):
        findings.append({"code": "hidden_characters", "where": where})
        text = HIDDEN.sub("", text)
    match = STRONG.search(text) or (prose and PROSE.search(text))
    if match:
        quote = " ".join(match.group(0).split())[:120]
        findings.append({"code": "instructions_to_evaluator", "where": where, "quote": quote})
    return text, bool(match)


def glob_regex(pattern):
    """* stays inside a folder and ** crosses folders. Upper and lower case are the same."""
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif pattern.startswith("**", i):
            out, i = out + ".*", i + 2
        elif pattern[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif pattern[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(pattern[i]), i + 1
    return re.compile(out, re.IGNORECASE)


def _pack_size(root):
    total = 0
    for path in root.glob("repo/.git/objects/pack/*"):
        try:
            total += path.stat().st_size
        except FileNotFoundError:
            pass  # Git renames its temporary packs
    return total


def _run(command, cwd, env, timeout, data=b""):
    # Temporary files, so a huge output never fills the memory.
    with tempfile.TemporaryFile() as src, tempfile.TemporaryFile() as dst:
        src.write(data)
        src.seek(0)
        end = time.monotonic() + timeout
        with subprocess.Popen(command, cwd=cwd, env=env, start_new_session=True,
                              stdin=src, stdout=dst, stderr=subprocess.DEVNULL) as proc:
            try:
                while proc.poll() is None:
                    if time.monotonic() >= end:
                        raise TimeoutError("the repository took too long")
                    if os.fstat(dst.fileno()).st_size > MAX_OUTPUT or _pack_size(cwd) > LIMIT:
                        raise ValueError("the repository is too big")
                    time.sleep(0.02)
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid, signal.SIGKILL)
        if os.fstat(dst.fileno()).st_size > MAX_OUTPUT or _pack_size(cwd) > LIMIT:
            raise ValueError("the repository is too big")
        if proc.returncode:
            raise RuntimeError(f"git failed ({proc.returncode})")
        dst.seek(0)
        return dst.read()


def inspect(url, sha, start, rubric):
    if clean_url(url) != url or not re.fullmatch("[a-f0-9]{40}", sha):
        raise ValueError("invalid repository")
    with tempfile.TemporaryDirectory() as tmp:
        return checkout(Path(tmp), url, sha, start, rubric)


def checkout(root, url, sha, start, rubric, protocol="https"):
    deadline = time.monotonic() + 90
    env = {
        "PATH": os.environ["PATH"], "HOME": str(root),
        "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_TERMINAL_PROMPT": "0", "GIT_LFS_SKIP_SMUDGE": "1",
        "GIT_ALLOW_PROTOCOL": protocol, "GIT_NO_LAZY_FETCH": "1", "GIT_NO_REPLACE_OBJECTS": "1",
    }
    base = ["git", "-c", "core.hooksPath=/dev/null", "-c", "http.followRedirects=false",
            "-c", "core.symlinks=false", "-c", "fetch.unpackLimit=1"]

    def git(*args, data=b""):
        return _run(base + list(args), root, env, deadline - time.monotonic(), data)

    def blob(path):
        return git("cat-file", "blob", blobs[path].decode())

    git("clone", "--no-checkout", "--no-recurse-submodules", "--no-tags", "--single-branch",
        "--filter=blob:limit=1m", "--template=", "--", url, "repo")
    base.extend(["-C", "repo"])
    try:
        git("cat-file", "-e", sha)
    except RuntimeError:  # the branch may have moved after the submission
        git("fetch", "--no-tags", "--no-recurse-submodules", "--filter=blob:limit=1m", "origin", sha)
    if git("rev-parse", "--verify", sha + "^{commit}").decode().strip() != sha:
        raise ValueError("commit not available")

    tree = git("ls-tree", "-rz", sha).split(b"\0")[:-1]
    if len(tree) > 20000:
        raise ValueError("the repository has too many files")
    blobs = {}
    for entry in tree:
        meta, path = entry.split(b"\t", 1)
        mode, kind, oid = meta.split()
        if kind == b"blob" and mode.startswith(b"100"):  # neither symlinks nor submodules
            blobs[path.decode(errors="replace")] = oid
    sizes = git("cat-file", "--batch-check=%(objectsize)",
                data=b"".join(oid + b"\n" for oid in blobs.values())).splitlines()
    names = list(blobs)
    # Blobs over 1 MB were not downloaded and show up as "missing".
    available = {p for p, s in zip(names, sizes, strict=True) if s.isdigit()}

    log = git("log", "--format=%cI%x09%ae%x09%s", sha).decode(errors="replace")
    history = [row.split("\t", 2) for row in log.split("\n") if row]
    dates = sorted(datetime.datetime.fromisoformat(row[0]) for row in history)
    languages = collections.Counter(LANG.get(Path(p).suffix.lower()[1:]) for p in names)
    languages.pop(None, None)
    readmes = [p for p in names if re.fullmatch(r"readme(?:\..*)?", p, re.IGNORECASE)]
    tests = [p for p in names if not p.startswith(".") and TEST.search(p)]
    facts = {
        "files": len(names), "languages": [name for name, _ in languages.most_common(8)],
        "has_readme": bool(readmes), "has_tests": bool(tests),
        "commits": len(history), "authors": len({row[1].lower() for row in history}),
        "first_commit": dates[0].isoformat(), "last_commit": dates[-1].isoformat(),
    }
    alerts = []
    if dates[0] < start:
        alerts.append({"code": "commits_before_start"})
    if len(names) <= 2 or not any(p not in readmes and not p.startswith(".") for p in names):
        alerts.append({"code": "almost_empty"})
    if len(available) < len(names):
        alerts.append({"code": "big_files_skipped"})

    # Hard limits of the rubric, checked on every file before the model sees anything.
    caps, wanted = {}, []
    for criterion in rubric:
        for cap in criterion.get("caps", []):
            pattern = glob_regex(cap["missing"])
            found = [p for p in names if pattern.fullmatch(p)]
            if "contains" in cap:
                needle = re.compile(cap["contains"], re.MULTILINE)
                found = [p for p in found[:20] if p in available and needle.search(blob(p).decode(errors="replace"))]
            wanted += found[:3]
            if not found:
                old = caps.get(criterion["id"])
                if not old or cap["max_score"] < old["max_score"]:
                    caps[criterion["id"]] = {"max_score": cap["max_score"], "missing": cap["missing"]}

    sources = [p for p in names if Path(p).suffix[1:] in LANG and not p.endswith(".min.js")]
    findings, withheld, samples = [], [], {}
    tree, log = {}, []  # what the model sees instead of the real names and messages
    for path in names:
        text, injected = scan(path[:120], path, findings)
        tree[path] = "[hidden name]" if injected else text
    for row in history:
        text, injected = scan("commit: " + row[2][:60], row[2], findings, prose=True)
        log.append(row[0] + " " + ("[hidden message]" if injected else text[:160]))
    notes = [p for p in names if p not in readmes and Path(p).suffix.lower() in (".md", ".mdx", ".rst")]
    order = readmes[:1] + wanted + sources[:1] + tests[:2] + notes[:3] + sources
    for path in list(dict.fromkeys(order))[:50]:
        if path not in available:
            continue
        raw = blob(path)
        if b"\0" in raw:
            continue
        prose = path in readmes or Path(path).suffix.lower() in (".md", ".txt", ".mdx", ".rst")
        content, injected = scan(path[:120], raw.decode(errors="replace"), findings, prose)
        if injected or tree[path] == "[hidden name]":
            withheld.append(tree[path][:250])  # people see the finding; the model never sees the file
            continue
        samples[path[:250]] = content[: 6000 if path in readmes else 3000]
        if len(samples) >= MAX_SAMPLES:
            break
    unique = list({str(f): f for f in findings}.values())[:12]
    context = {
        "facts": facts, "tree": "\n".join(tree.values())[:8000], "samples": samples, "withheld": withheld,
        "log": log[:30],
    }
    return {"facts": facts, "alerts": alerts, "caps": caps, "findings": unique,
            "context": context, "paths": frozenset(names)}

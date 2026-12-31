#!/usr/bin/env python3
"""Fait vivre le profil : avance la course et rafraîchit les données.

  update.py move      un kilomètre par issue « race: next km » ouverte
  update.py refresh   relit les contributions et les PR Seego, puis fait comme move
  update.py reply     répond aux issues traitées et les ferme (après publication)

Variables : GITHUB_TOKEN, GITHUB_REPOSITORY (owner/repo), STATE_DIR (dossier de la branche race).
Le titre et le texte des issues ne servent jamais à construire une commande ou une image.
"""
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

import race

ROOT = Path(__file__).resolve().parent.parent
TITLE = "race: next km"
SEEGO = "loucabaigneres/seego"
SHOWN = 4
# PR mises en avant : ce qui parle de livraison et d'exploitation
OPS = re.compile(r"docker|\bci\b|workflow|changesets|cloudflare|render\b|renovate|backup|sauvegarde|egress|proxy"
                 r"|dépendance|faille|sécurité|déploi|monitoring|terraform|migration", re.I)
QUERY = """query($login: String!) { user(login: $login) { contributionsCollection { contributionCalendar {
  weeks { contributionDays { contributionCount } } } } } }"""


def api(path, data=None, method=None):
    req = urllib.request.Request(
        "https://api.github.com" + path, method=method,
        data=None if data is None else json.dumps(data).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json",
                 "User-Agent": "profile-race"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


# ---------- la course ----------
def advance(state):
    """Un kilomètre de plus ; après l'arrivée, le clic suivant relance une course."""
    if state["km"] >= race.TOTAL:
        state["km"] = 0
        return "A new race has started. The athlete is in the water."
    state["km"] += 1
    if state["km"] == race.TOTAL:
        state["finished"] += 1
        return f"You brought the athlete across the finish line, after {race.TOTAL} km. Thank you!"
    return f"Thank you! The athlete is now at kilometre {state['km']} of {race.TOTAL}."


def play(state, issues):
    """Un kilomètre par personne et par passage. Renvoie les réponses à publier."""
    replies, seen = [], set()
    for issue in issues:
        if "pull_request" in issue or issue["title"].strip().lower() != TITLE:
            continue
        who = (issue.get("user") or {}).get("login")
        text = "You already moved the athlete a moment ago. Come back later for another kilometre." if who in seen else advance(state)
        seen.add(who)
        replies.append({"number": issue["number"], "text": text})
    return replies


def draw(state, folder):
    for theme in race.THEMES:
        (folder / f"race-{theme}.svg").write_text(race.render(state["km"], theme, state["weeks"]), encoding="utf-8")
    (folder / "move.svg").write_text(race.button(state["km"]), encoding="utf-8")


# ---------- les données ----------
def weekly(login):
    res = api("/graphql", {"query": QUERY, "variables": {"login": login}})
    if res.get("errors"):
        sys.exit(json.dumps(res["errors"]))
    weeks = res["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]


def clean(title):
    title = re.sub(r"^\w+/[\w-]+\s*[-:]\s*", "", title.strip())      # « Feat/996 - »
    title = re.sub(r"\s*\([^()]*\)\s*$", "", title)                  # précision finale entre parenthèses
    return re.sub(r"([\\\[\]<>`*_|])", r"\\\1", title)


def pick(prs):
    """Les PR d'exploitation les plus récentes, complétées par les autres si besoin."""
    prs = [p for p in prs if not re.match(r"(release|merge)\b", p["title"], re.I)]
    prs.sort(key=lambda p: p["closed_at"], reverse=True)
    ops = [p for p in prs if OPS.search(p["title"])]
    chosen = (ops + [p for p in prs if p not in ops])[:SHOWN]
    return sorted(chosen, key=lambda p: p["closed_at"], reverse=True)


def seego_list(prs):
    out = []
    for p in pick(prs):
        d = date.fromisoformat(p["closed_at"][:10])
        out.append(f"- [{clean(p['title'])}](https://github.com/{SEEGO}/pull/{int(p['number'])}), {d:%b} {d.day}")
    return "\n".join(out)


def fill(readme, body):
    return re.sub(r"(<!-- seego:start -->\n).*?(<!-- seego:end -->)", lambda m: m[1] + body + "\n" + m[2], readme, flags=re.S)


def main(command):
    repo = os.environ["GITHUB_REPOSITORY"]
    login, folder = repo.split("/")[0], Path(os.environ["STATE_DIR"])
    pending = Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "race-replies.json"

    if command == "reply":
        for r in json.loads(pending.read_text()):
            api(f"/repos/{repo}/issues/{r['number']}/comments", {"body": f"{r['text']}\n\n[Back to the race](https://github.com/{login})"})
            api(f"/repos/{repo}/issues/{r['number']}", {"state": "closed", "state_reason": "completed"}, "PATCH")
        return

    file = folder / "race.json"
    state = {"km": 0, "finished": 0, "weeks": []}
    if file.exists():
        state.update(json.loads(file.read_text()))
    if command == "refresh":
        state["weeks"] = weekly(login)
        q = urllib.parse.quote(f"repo:{SEEGO} is:pr is:merged author:{login}")
        prs = api(f"/search/issues?q={q}&sort=created&order=desc&per_page=50")["items"]
        if prs:                                                       # jamais de liste vidée par une panne
            path = ROOT / "README.md"
            path.write_text(fill(path.read_text(encoding="utf-8"), seego_list(prs)), encoding="utf-8")
    issues = api(f"/repos/{repo}/issues?state=open&sort=created&direction=asc&per_page=100")
    replies = play(state, issues)
    folder.mkdir(parents=True, exist_ok=True)
    draw(state, folder)
    file.write_text(json.dumps(state) + "\n")
    pending.write_text(json.dumps(replies))
    print(f"km {state['km']}/{race.TOTAL}, {len(replies)} issue(s) traitée(s)")


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("move", "refresh", "reply"):
        sys.exit(__doc__)
    main(sys.argv[1])

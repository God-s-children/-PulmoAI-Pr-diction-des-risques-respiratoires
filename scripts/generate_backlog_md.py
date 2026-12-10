#!/usr/bin/env python3
"""
Génère docs/05_backlog.md depuis les fichiers YAML de docs/tickets.
Le document est entièrement reconstruit à chaque exécution : ne pas le modifier à la main.
"""
import re
from collections import OrderedDict
from pathlib import Path

import yaml

ROOT = Path(__file__).parent.parent
TICKETS_DIR = ROOT / "docs" / "tickets"
OUTPUT_MD = ROOT / "docs" / "05_backlog.md"
HEURES = {"S": 8, "M": 16, "L": 32}


def load_tickets():
    files = sorted(TICKETS_DIR.glob("PULMO-*.yaml"))
    return [yaml.safe_load(f.read_text(encoding="utf-8")) for f in files]


def epic_key(epic):
    m = re.match(r"(\d+)", epic or "")
    return int(m.group(1)) if m else 999


def ticket_md(t, titres):
    lines = [f"### {t['id']} · {t['titre']}", ""]
    deps = ", ".join(f"{d} ({titres.get(d, '?')})" for d in t.get("dependances", [])) or "aucune"
    lines += [
        f"- **Estimation :** {t.get('estimation', '?')}",
        f"- **Priorité :** {t.get('priorite', '?')}",
        f"- **Jalon :** {t.get('jalon', '?')}",
        f"- **Dépendances :** {deps}",
        "",
        "**Contexte**",
        "",
        t.get("contexte", "").strip(),
        "",
        "**Objectif**",
        "",
        t.get("objectif", "").strip(),
        "",
        "**Tâches**",
        "",
    ]
    lines += [f"- {x}" for x in t.get("taches", [])]
    lines += ["", "**Critères de validation**", ""]
    lines += [f"- [ ] {x}" for x in t.get("criteres", [])]
    lines += ["", "**Comment vérifier**", ""]
    lines += [f"{i}. {x}" for i, x in enumerate(t.get("verification", []), 1)]
    if t.get("commandes"):
        lines += ["", "```bash", *t["commandes"], "```"]
    if t.get("hors_perimetre", "").strip():
        lines += ["", f"**Hors périmètre :** {t['hors_perimetre'].strip()}"]
    if t.get("revisions"):
        lines += ["", "**Révisions :**", ""]
        lines += [f"- {r}" for r in t["revisions"]]
    lines += ["", "---", ""]
    return lines


def main():
    tickets = load_tickets()
    titres = {t["id"]: t["titre"] for t in tickets}
    epics = OrderedDict()
    for t in sorted(tickets, key=lambda t: (epic_key(t["epic"]), t["id"])):
        epics.setdefault(t["epic"], []).append(t)

    mvp = [t for t in tickets if t.get("priorite") == "MVP"]
    post = [t for t in tickets if t.get("priorite") != "MVP"]
    h_mvp = sum(HEURES.get(t.get("estimation"), 0) for t in mvp)
    h_post = sum(HEURES.get(t.get("estimation"), 0) for t in post)

    out = [
        f"# 05. Backlog PulmoAI · {len(tickets)} tickets",
        "",
        "Ce document est généré par `scripts/generate_backlog_md.py` à partir des fichiers "
        "`docs/tickets/PULMO-*.yaml`, qui sont la référence et sont synchronisés avec les issues GitHub. "
        "Ne pas le modifier à la main.",
        "",
        f"- **Tickets :** {len(tickets)} ({len(mvp)} MVP, {len(post)} après le MVP)",
        f"- **Charge MVP :** {h_mvp} h, soit {h_mvp / 20:.1f} semaines à 20 h par semaine "
        f"({h_mvp * 1.3 / 20:.1f} semaines avec 30 % de marge)",
        f"- **Charge après le MVP :** {h_post} h, soit {h_post / 20:.1f} semaines",
        "- **Barème :** S = 8 h, M = 16 h, L = 32 h",
        "",
        "## Synthèse par epic",
        "",
        "| Epic | Tickets | MVP | Après MVP | Charge MVP (h) |",
        "|------|---------|-----|-----------|----------------|",
    ]
    for epic, lst in epics.items():
        n_mvp = sum(1 for t in lst if t.get("priorite") == "MVP")
        h = sum(HEURES.get(t.get("estimation"), 0) for t in lst if t.get("priorite") == "MVP")
        ids = ", ".join(t["id"][-3:] for t in lst)
        out.append(f"| {epic} ({ids}) | {len(lst)} | {n_mvp} | {len(lst) - n_mvp} | {h} |")
    out += ["", "---", ""]
    for epic, lst in epics.items():
        out += [f"## Epic {epic}", ""]
        for t in lst:
            out += ticket_md(t, titres)
    OUTPUT_MD.write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")
    print(f"✓ {OUTPUT_MD} généré ({len(tickets)} tickets, {len(epics)} epics)")


if __name__ == "__main__":
    main()

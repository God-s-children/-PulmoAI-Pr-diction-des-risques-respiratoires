#!/usr/bin/env python3
"""
Réécrit les corps et titres des issues GitHub PulmoAI depuis les YAML sources (nouvelle structure).
Corrige l'encodage UTF-8 et génère un Markdown clair et professionnel.
Compatible Windows PowerShell, Python 3.11+.
"""
import yaml
import subprocess
import json
import sys
import tempfile
import argparse
from pathlib import Path

TICKETS_DIR = Path(__file__).parent.parent / "docs" / "tickets"
NB_TICKETS = len(list(TICKETS_DIR.glob("PULMO-*.yaml")))
REPO = "God-s-children/-PulmoAI-Pr-diction-des-risques-respiratoires"

def run_gh(args):
    """Execute gh command with UTF-8 encoding."""
    result = subprocess.run(
        ["gh"] + args,
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='strict',
        check=False
    )
    if result.returncode != 0:
        return None
    return result.stdout.strip()

def load_ticket(ticket_id):
    """Charge un ticket YAML en UTF-8."""
    ticket_file = TICKETS_DIR / f"{ticket_id}.yaml"
    with open(ticket_file, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)

def get_issue_mapping():
    """Récupère la correspondance PULMO-xxx -> (numéro, titre actuel)."""
    result = run_gh([
        "issue", "list",
        "--repo", REPO,
        "--state", "all",
        "--limit", "300",
        "--json", "number,title"
    ])
    
    if not result:
        print("ERREUR: Impossible de récupérer la liste des issues")
        return {}
    
    try:
        issues = json.loads(result)
        mapping = {}
        for issue in issues:
            title = issue['title']
            if title.startswith('PULMO-'):
                pulmo_id = title.split()[0]
                mapping[pulmo_id] = {
                    'number': issue['number'],
                    'current_title': title
                }
        return mapping
    except Exception as e:
        print(f"ERREUR parsing JSON issues: {e}")
        return {}

def format_issue_body(ticket, issue_mapping):
    """Formate le corps de l'issue en Markdown depuis la nouvelle structure YAML."""
    lines = []
    
    # Contexte
    lines.append("## Contexte")
    lines.append("")
    contexte = ticket.get('contexte', '').strip()
    lines.append(contexte)
    lines.append("")
    
    # Objectif
    lines.append("## Objectif")
    lines.append("")
    objectif = ticket.get('objectif', '').strip()
    lines.append(objectif)
    lines.append("")
    
    # Tâches à réaliser
    lines.append("## Tâches à réaliser")
    lines.append("")
    taches = ticket.get('taches', [])
    for tache in taches:
        if isinstance(tache, str):
            tache_clean = tache.replace('\n', ' ').strip()
        else:
            tache_clean = str(tache).replace('\n', ' ').strip()
        lines.append(f"- {tache_clean}")
    lines.append("")
    
    # Critères de validation (cases à cocher)
    lines.append("## Critères de validation")
    lines.append("")
    criteres = ticket.get('criteres', [])
    for critere in criteres:
        if isinstance(critere, str):
            critere_clean = critere.replace('\n', ' ').strip()
        else:
            critere_clean = str(critere).replace('\n', ' ').strip()
        lines.append(f"- [ ] {critere_clean}")
    lines.append("")
    
    # Comment vérifier
    lines.append("## Comment vérifier")
    lines.append("")
    verification = ticket.get('verification', [])
    if verification:
        for i, etape in enumerate(verification, 1):
            if isinstance(etape, str):
                etape_clean = etape.replace('\n', ' ').strip()
            else:
                etape_clean = str(etape).replace('\n', ' ').strip()
            lines.append(f"{i}. {etape_clean}")
        lines.append("")
    
    commandes = ticket.get('commandes', [])
    if commandes:
        lines.append("**Commandes à exécuter :**")
        lines.append("")
        lines.append("```bash")
        for cmd in commandes:
            lines.append(cmd.strip())
        lines.append("```")
        lines.append("")
    
    # Hors périmètre
    hors_perimetre = ticket.get('hors_perimetre', '').strip()
    if hors_perimetre:
        lines.append("## Hors périmètre")
        lines.append("")
        lines.append(hors_perimetre)
        lines.append("")
    
    # Dépendances
    lines.append("## Dépendances")
    lines.append("")
    deps = ticket.get('dependances', [])
    if deps:
        for dep in deps:
            issue_data = issue_mapping.get(dep, {})
            issue_num = issue_data.get('number')
            # Charger le titre du ticket de dépendance
            try:
                dep_ticket = load_ticket(dep)
                dep_titre = dep_ticket.get('titre', dep)
            except:
                dep_titre = dep
            
            if issue_num:
                lines.append(f"- #{issue_num} {dep} : {dep_titre}")
            else:
                lines.append(f"- {dep} : {dep_titre}")
    else:
        lines.append("Aucune")
    lines.append("")
    
    # Informations
    lines.append("## Informations")
    lines.append("")
    lines.append(f"**Estimation :** {ticket.get('estimation', '?')}")
    lines.append(f"**Priorité :** {ticket.get('priorite', '?')}")
    lines.append(f"**Jalon :** {ticket.get('jalon', '?')}")
    lines.append(f"**Epic :** {ticket.get('epic', '?')}")
    lines.append("")
    
    # Definition of Done
    lines.append("## Definition of Done")
    lines.append("")
    dod = ticket.get('dod', 'Tests passent CI; code revu; doc à jour; merge main')
    lines.append(dod)
    
    # Notes de révision (historique des modifications du ticket)
    revisions = ticket.get('revisions', [])
    if revisions:
        lines.append("")
        lines.append("---")
        for note in revisions:
            lines.append(f"*{note.strip()}*")
    
    return "\n".join(lines)

def has_mojibake(text):
    """Détecte les caractères mojibake typiques."""
    mojibake_patterns = ['Ã', 'â€', 'Ã©', 'Ã¨', 'Ã ', 'Ãƒ']
    for pattern in mojibake_patterns:
        if pattern in text:
            return True
    return False

def rewrite_issue(ticket_id, issue_data, issue_mapping, dry_run=False):
    """Réécrit le titre et le corps d'une issue depuis le YAML."""
    # Charger ticket YAML
    ticket = load_ticket(ticket_id)
    issue_num = issue_data['number']
    
    # Nouveau titre
    new_title = f"{ticket_id} · {ticket.get('titre', 'Sans titre')}"
    
    # Nouveau corps
    new_body = format_issue_body(ticket, issue_mapping)
    
    # Garde-fou mojibake
    if has_mojibake(new_body):
        print(f"✗ {ticket_id} -> ERREUR: mojibake détecté dans le corps (Ã, â€)")
        return False
    
    if dry_run:
        # Mode dry-run: écrire dans fichier
        output_file = Path(__file__).parent.parent / f"preview_{ticket_id}.md"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(f"# {new_title}\n\n")
            f.write(new_body)
        print(f"✓ {ticket_id} -> preview écrit dans {output_file}")
        return True
    
    # Écrire corps dans fichier temporaire UTF-8 sans BOM
    with tempfile.NamedTemporaryFile(
        mode='w',
        encoding='utf-8',
        suffix='.md',
        delete=False
    ) as f:
        f.write(new_body)
        body_file = f.name
    
    # Mettre à jour le titre ET le corps via gh
    result_title = run_gh([
        "issue", "edit", str(issue_num),
        "--repo", REPO,
        "--title", new_title
    ])
    
    result_body = run_gh([
        "issue", "edit", str(issue_num),
        "--repo", REPO,
        "--body-file", body_file
    ])
    
    # Nettoyer fichier temporaire
    try:
        Path(body_file).unlink()
    except:
        pass
    
    if result_title is not None and result_body is not None:
        print(f"✓ {ticket_id} -> #{issue_num} titre et corps mis à jour")
        return True
    else:
        print(f"✗ {ticket_id} -> #{issue_num} ÉCHEC gh edit")
        return False

def main():
    parser = argparse.ArgumentParser(
        description='Réécrit titres et corps des issues GitHub PulmoAI depuis YAML'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Mode test: génère seulement preview_<id>.md sans toucher GitHub'
    )
    parser.add_argument(
        '--id',
        type=str,
        help='ID du ticket pour dry-run (ex: PULMO-002)'
    )
    args = parser.parse_args()
    
    print("=" * 60)
    print("RÉÉCRITURE ISSUES GITHUB PULMOAI")
    print("=" * 60)
    print()
    
    if args.dry_run and not args.id:
        print("ERREUR: --dry-run nécessite --id <PULMO-xxx>")
        return 1
    
    if args.dry_run:
        print(f"MODE DRY-RUN: génération preview_{args.id}.md uniquement\n")
    
    # Récupérer mapping PULMO-xxx -> (numéro, titre)
    print("Récupération mapping issues GitHub...")
    issue_mapping = get_issue_mapping()
    
    if not issue_mapping:
        print("ERREUR: Aucune issue récupérée. Vérifiez la connexion gh.")
        return 1
    
    print(f"✓ {len(issue_mapping)} issues trouvées\n")
    
    if args.dry_run:
        # Mode dry-run: seulement le ticket spécifié
        issue_data = issue_mapping.get(args.id)
        if not issue_data:
            print(f"ERREUR: {args.id} non trouvé dans les issues GitHub")
            return 1
        
        success = rewrite_issue(args.id, issue_data, issue_mapping, dry_run=True)
        if success:
            print("\n✅ Preview généré avec succès")
            return 0
        else:
            print("\n❌ Échec génération preview")
            return 1
    
    # Mode normal: traiter tous les tickets
    print(f"Réécriture titres et corps des {NB_TICKETS} issues...\n")
    
    success_count = 0
    failed_tickets = []
    
    for i in range(1, NB_TICKETS + 1):
        ticket_id = f"PULMO-{i:03d}"
        issue_data = issue_mapping.get(ticket_id)
        
        if not issue_data:
            print(f"⊘ {ticket_id} -> pas d'issue GitHub trouvée")
            failed_tickets.append(ticket_id)
            continue
        
        if rewrite_issue(ticket_id, issue_data, issue_mapping, dry_run=False):
            success_count += 1
        else:
            failed_tickets.append(ticket_id)
        
        sys.stdout.flush()
    
    # Rapport final
    print("\n" + "=" * 60)
    print("RAPPORT FINAL")
    print("=" * 60)
    print(f"Issues mises à jour : {success_count}/{NB_TICKETS}")
    
    if failed_tickets:
        print(f"\n⚠ {len(failed_tickets)} tickets échoués :")
        for tid in failed_tickets[:10]:
            print(f"  - {tid}")
        if len(failed_tickets) > 10:
            print(f"  ... et {len(failed_tickets) - 10} autres")
    else:
        print("\n✅ Toutes les issues mises à jour avec succès")
    
    return 0 if success_count == NB_TICKETS else 1

if __name__ == '__main__':
    sys.exit(main())

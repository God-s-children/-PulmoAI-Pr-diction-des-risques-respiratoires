#!/usr/bin/env python3
"""
Crée les issues GitHub PulmoAI depuis les fichiers YAML.
Compatible Windows PowerShell, Python 3.11+, idempotent.
"""
import yaml
import subprocess
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from rewrite_issue_bodies import format_issue_body as format_full_body  # même format que les issues existantes

TICKETS_DIR = Path(__file__).parent.parent / "docs" / "tickets"
NB_TICKETS = len(list(TICKETS_DIR.glob("PULMO-*.yaml")))
REPO = "God-s-children/-PulmoAI-Pr-diction-des-risques-respiratoires"

def run_gh(args):
    """Execute gh command and return output."""
    result = subprocess.run(
        ["gh"] + args,
        capture_output=True,
        text=True,
        check=False
    )
    if result.returncode != 0:
        print(f"ERROR: gh {' '.join(args)}")
        print(f"stdout: {result.stdout}")
        print(f"stderr: {result.stderr}")
        return None
    return result.stdout.strip()

def load_tickets():
    """Charge tous les tickets YAML triés."""
    tickets = []
    for i in range(1, NB_TICKETS + 1):
        ticket_file = TICKETS_DIR / f"PULMO-{i:03d}.yaml"
        with open(ticket_file, 'r', encoding='utf-8') as f:
            ticket = yaml.safe_load(f)
            tickets.append(ticket)
    return tickets

def get_existing_labels():
    """Récupère les labels existants."""
    result = run_gh(["label", "list", "--repo", REPO, "--json", "name", "--limit", "1000"])
    if result:
        try:
            labels = json.loads(result)
            return set(l['name'] for l in labels)
        except:
            pass
    return set()

def get_existing_milestones():
    """Récupère les milestones existants (titre -> titre pour compatibilité)."""
    result = run_gh(["api", f"/repos/{REPO}/milestones?state=all&per_page=100"])
    if result:
        try:
            milestones = json.loads(result)
            return {m['title']: m['title'] for m in milestones}
        except:
            pass
    return {}

def get_existing_issues():
    """Récupère les issues existantes PULMO-xxx."""
    result = run_gh(["issue", "list", "--repo", REPO, "--state", "all", "--limit", "200", "--json", "number,title"])
    if result:
        try:
            issues = json.loads(result)
            existing = {}
            for issue in issues:
                title = issue['title']
                if title.startswith('PULMO-'):
                    pulmo_id = title.split()[0]  # "PULMO-001"
                    existing[pulmo_id] = issue['number']
            return existing
        except:
            pass
    return {}

def create_labels_and_milestones(tickets):
    """Crée les labels et milestones nécessaires (idempotent)."""
    epics = set(t.get('epic', '') for t in tickets)
    priorities = set(t.get('priorite', '') for t in tickets)
    jalons = set(t.get('jalon', '') for t in tickets)
    
    print("Vérification labels existants...")
    existing_labels = get_existing_labels()
    print(f"→ {len(existing_labels)} labels existants")
    
    print("Création labels manquants...")
    all_labels = []
    
    # Labels epic
    for epic in sorted(epics):
        if epic:
            label_name = f"epic:{epic}"
            if label_name not in existing_labels:
                run_gh(["label", "create", label_name, "--repo", REPO, "--color", "0366d6", "--force"])
            all_labels.append(label_name)
    
    # Labels priorité
    for prio in sorted(priorities):
        if prio:
            label_name = f"priorite:{prio}"
            if label_name not in existing_labels:
                color = "d73a4a" if prio == "MVP" else "fbca04"
                run_gh(["label", "create", label_name, "--repo", REPO, "--color", color, "--force"])
            all_labels.append(label_name)
    
    # Labels mvp/post-mvp
    if "mvp" not in existing_labels:
        run_gh(["label", "create", "mvp", "--repo", REPO, "--color", "0e8a16", "--force"])
    if "post-mvp" not in existing_labels:
        run_gh(["label", "create", "post-mvp", "--repo", REPO, "--color", "fbca04", "--force"])
    all_labels.extend(["mvp", "post-mvp"])
    
    print(f"✓ {len(all_labels)} labels prêts")
    
    # Milestones
    print("Vérification milestones existants...")
    existing_milestones = get_existing_milestones()
    print(f"→ {len(existing_milestones)} milestones existants")
    
    print("Création milestones manquants...")
    milestones = {}
    
    for jalon in sorted(jalons):
        if jalon and jalon != "POST":
            if jalon not in existing_milestones:
                result = run_gh([
                    "api", f"/repos/{REPO}/milestones",
                    "-X", "POST",
                    "-f", f"title={jalon}",
                    "-f", "state=open"
                ])
            milestones[jalon] = jalon  # Titre -> Titre
    
    # Milestone POST-MVP
    post_title = "Post-MVP"
    if post_title not in existing_milestones:
        run_gh([
            "api", f"/repos/{REPO}/milestones",
            "-X", "POST",
            "-f", f"title={post_title}",
            "-f", "state=open"
        ])
    milestones['POST'] = post_title
    
    print(f"✓ {len(milestones)} milestones prêts")
    
    return all_labels, milestones

def format_issue_body(ticket):
    """Formate le corps de l'issue en Markdown."""
    lines = []
    
    # Description
    lines.append("## Description")
    lines.append("")
    lines.append(ticket.get('description', '').strip())
    lines.append("")
    
    # Critères de validation (cases à cocher)
    lines.append("## Critères de validation")
    lines.append("")
    for critere in ticket.get('criteres', []):
        lines.append(f"- [ ] {critere}")
    lines.append("")
    
    # Comment vérifier
    lines.append("## Comment vérifier")
    lines.append("")
    lines.append("```bash")
    lines.append(ticket.get('comment_verifier', '').strip())
    lines.append("```")
    lines.append("")
    
    # Dépendances (sera mis à jour après création de toutes les issues)
    deps = ticket.get('dependances', [])
    if deps:
        lines.append("## Dépendances")
        lines.append("")
        for dep in deps:
            lines.append(f"- {dep} (sera lié après création)")
        lines.append("")
    
    # Estimation
    lines.append("## Métadonnées")
    lines.append("")
    lines.append(f"**Estimation :** {ticket.get('estimation', '?')}")
    lines.append(f"**Priorité :** {ticket.get('priorite', '?')}")
    lines.append(f"**Jalon :** {ticket.get('jalon', '?')}")
    lines.append(f"**Epic :** {ticket.get('epic', '?')}")
    
    return "\n".join(lines)

def create_issues(tickets, milestones):
    """Crée les issues GitHub manquantes (idempotent)."""
    print("\nVérification issues existantes...")
    existing_issues = get_existing_issues()
    print(f"→ {len(existing_issues)} issues PULMO-xxx existantes")
    
    print("\nCréation issues manquantes...")
    issue_mapping = {}  # PULMO-XXX -> issue number
    
    for i, ticket in enumerate(tickets, 1):
        tid = ticket['id']
        
        # Vérifier si existe déjà
        if tid in existing_issues:
            issue_num = existing_issues[tid]
            issue_mapping[tid] = str(issue_num)
            print(f"⊙ {tid} -> #{issue_num} (existe)")
            continue
        
        titre = ticket['titre']
        epic = ticket.get('epic', '')
        priorite = ticket.get('priorite', '')
        jalon = ticket.get('jalon', '')
        
        # Titre issue
        issue_title = f"{tid} · {titre}"
        
        # Corps issue
        issue_body = format_full_body(ticket, {})
        
        # Écrire corps dans fichier temporaire UTF-8 (compatible Windows)
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', suffix='.md', delete=False) as f:
            f.write(issue_body)
            body_file = f.name
        
        # Labels
        labels = []
        if epic:
            labels.append(f"epic:{epic}")
        if priorite:
            labels.append(f"priorite:{priorite}")
        if priorite == "MVP":
            labels.append("mvp")
        else:
            labels.append("post-mvp")
        
        # Milestone (utiliser TITRE, pas numéro)
        milestone_title = milestones.get(jalon if jalon != "POST" else "POST", None)
        
        # Créer l'issue
        cmd = [
            "issue", "create",
            "--repo", REPO,
            "--title", issue_title,
            "--body-file", body_file
        ]
        
        for label in labels:
            cmd.extend(["--label", label])
        
        if milestone_title:
            cmd.extend(["--milestone", milestone_title])
        
        result = run_gh(cmd)
        
        # Nettoyer fichier temporaire
        try:
            Path(body_file).unlink()
        except:
            pass
        
        if result:
            # Extraire le numéro d'issue de l'URL
            issue_url = result
            issue_num = issue_url.split('/')[-1]
            issue_mapping[tid] = issue_num
            print(f"✓ {tid} -> #{issue_num}")
        else:
            print(f"✗ {tid} FAILED")
            issue_mapping[tid] = None
        
        sys.stdout.flush()
    
    return issue_mapping

def update_dependencies(tickets, issue_mapping):
    """Met à jour les dépendances dans les issues avec les liens GitHub."""
    print("\nMise à jour des dépendances...")
    
    for ticket in tickets:
        tid = ticket['id']
        deps = ticket.get('dependances', [])
        
        if not deps or not issue_mapping.get(tid):
            continue
        
        issue_num = issue_mapping[tid]
        
        # Récupérer le corps actuel
        result = run_gh(["issue", "view", issue_num, "--repo", REPO, "--json", "body"])
        if not result:
            continue
        
        try:
            issue_data = json.loads(result)
            current_body = issue_data['body']
        except:
            continue
        
        # Remplacer les dépendances
        lines = current_body.split('\n')
        new_lines = []
        in_deps = False
        
        for line in lines:
            if line.startswith('## Dépendances'):
                in_deps = True
                new_lines.append(line)
                new_lines.append('')
                for dep in deps:
                    dep_num = issue_mapping.get(dep)
                    if dep_num:
                        new_lines.append(f"- {dep} → #{dep_num}")
                    else:
                        new_lines.append(f"- {dep}")
                new_lines.append('')
                continue
            elif in_deps and line.startswith('##'):
                in_deps = False
            elif in_deps and line.startswith('- '):
                continue  # Skip old dependency lines
            
            new_lines.append(line)
        
        new_body = '\n'.join(new_lines)
        
        # Mettre à jour l'issue
        run_gh([
            "issue", "edit", issue_num,
            "--repo", REPO,
            "--body", new_body
        ])
        
        print(f"✓ {tid} dépendances liées")

def main():
    print("=" * 60)
    print("CRÉATION ISSUES GITHUB PULMOAI")
    print("=" * 60)
    print()
    
    print("Chargement tickets YAML...")
    tickets = load_tickets()
    print(f"✓ {len(tickets)} tickets chargés\n")
    
    # Créer labels et milestones
    labels, milestones = create_labels_and_milestones(tickets)
    
    # Créer les issues
    issue_mapping = create_issues(tickets, milestones)
    
    # Mettre à jour les dépendances
    update_dependencies(tickets, issue_mapping)
    
    # Rapport final
    print("\n" + "=" * 60)
    print("RAPPORT FINAL")
    print("=" * 60)
    
    created_count = sum(1 for v in issue_mapping.values() if v is not None)
    issue_numbers = [int(v) for v in issue_mapping.values() if v is not None]
    
    print(f"Issues créées : {created_count}/{len(tickets)}")
    if issue_numbers:
        print(f"Plage numéros : #{min(issue_numbers)} - #{max(issue_numbers)}")
    print(f"Labels créés : {len(labels)}")
    print(f"Milestones créés : {len(milestones)}")
    print(f"Lien : https://github.com/{REPO}/issues")
    
    if created_count < len(tickets):
        print(f"\n⚠ ATTENTION : {len(tickets) - created_count} issues ont échoué")
        failed = [tid for tid, num in issue_mapping.items() if num is None]
        print(f"Tickets échoués : {', '.join(failed[:10])}")
    else:
        print("\n✅ Toutes les issues créées avec succès")

if __name__ == '__main__':
    main()

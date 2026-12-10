#!/usr/bin/env python3
"""
Vérifie la qualité du backlog PulmoAI avec la nouvelle structure YAML.
Vérifie : contexte, objectif, >=3 tâches, >=5 critères finissant par un point,
>=2 vérifications, pas de tirets cadratins, dépendances valides, pas de cycles.
"""
import yaml
import csv
import re
from pathlib import Path
from collections import defaultdict

TICKETS_DIR = Path(__file__).parent.parent / "docs" / "tickets"
NB_TICKETS = len(list(TICKETS_DIR.glob("PULMO-*.yaml")))
INDEX_CSV = TICKETS_DIR / "_index.csv"

def load_tickets():
    """Charge tous les tickets YAML."""
    tickets = {}
    for i in range(1, NB_TICKETS + 1):
        ticket_file = TICKETS_DIR / f"PULMO-{i:03d}.yaml"
        if not ticket_file.exists():
            print(f"❌ ERREUR: {ticket_file} manquant")
            continue
        with open(ticket_file, 'r', encoding='utf-8') as f:
            ticket = yaml.safe_load(f)
            tickets[ticket['id']] = ticket
    return tickets

def load_index_csv():
    """Charge _index.csv pour cohérence."""
    if not INDEX_CSV.exists():
        return {}
    index = {}
    with open(INDEX_CSV, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            index[row['id']] = row
    return index

def check_count(tickets):
    """Vérifie que les tickets sont numérotés de 1 à NB_TICKETS sans trou."""
    count = len(tickets)
    if count == NB_TICKETS and count > 0:
        print(f"✓ Nombre tickets: {count} OK")
        return True
    else:
        print(f"❌ ERREUR: {count} tickets (attendu {NB_TICKETS})")
        return False

def check_structure(tickets):
    """Vérifie la présence des champs obligatoires de la nouvelle structure."""
    errors = []
    required_fields = ['contexte', 'objectif', 'taches', 'criteres', 'verification']
    
    for tid, ticket in sorted(tickets.items()):
        for field in required_fields:
            if field not in ticket or not ticket[field]:
                errors.append(f"{tid}: champ '{field}' manquant ou vide")
    
    if errors:
        print(f"❌ ERREUR: {len(errors)} champs manquants:")
        for err in errors[:10]:
            print(f"  - {err}")
        if len(errors) > 10:
            print(f"  ... et {len(errors) - 10} autres")
        return False
    else:
        print(f"✓ Structure: tous les champs obligatoires présents")
        return True

def check_taches(tickets):
    """Vérifie que chaque ticket a au moins 3 tâches."""
    errors = []
    min_taches = 100
    
    for tid, ticket in sorted(tickets.items()):
        taches = ticket.get('taches', [])
        count = len(taches)
        min_taches = min(min_taches, count)
        
        if count < 3:
            errors.append(f"{tid}: {count} tâches (< 3)")
    
    if errors:
        print(f"❌ ERREUR: {len(errors)} tickets avec < 3 tâches:")
        for err in errors[:10]:
            print(f"  - {err}")
        return False
    else:
        print(f"✓ Tâches: toutes >=3 (min={min_taches})")
        return True

def check_criteres(tickets):
    """Vérifie que chaque ticket a au moins 5 critères finissant par un point."""
    errors = []
    min_criteres = 100
    total_criteres = 0
    
    for tid, ticket in sorted(tickets.items()):
        criteres = ticket.get('criteres', [])
        count = len(criteres)
        total_criteres += count
        min_criteres = min(min_criteres, count)
        
        if count < 5:
            errors.append(f"{tid}: {count} critères (< 5)")
            continue
        
        # Vérifier que chaque critère finit par un point
        for i, critere in enumerate(criteres):
            if not critere.strip().endswith('.'):
                errors.append(f"{tid}: critère {i+1} ne finit pas par un point")
                break
    
    if errors:
        print(f"❌ ERREUR: {len(errors)} problèmes critères:")
        for err in errors[:10]:
            print(f"  - {err}")
        return False
    else:
        avg = total_criteres / len(tickets)
        print(f"✓ Critères: tous >=5 finissant par un point (min={min_criteres}, moyenne={avg:.1f})")
        return True

def check_verification(tickets):
    """Vérifie que chaque ticket a au moins 2 étapes de vérification."""
    errors = []
    min_verif = 100
    
    for tid, ticket in sorted(tickets.items()):
        verification = ticket.get('verification', [])
        count = len(verification)
        min_verif = min(min_verif, count)
        
        if count < 2:
            errors.append(f"{tid}: {count} étapes vérification (< 2)")
    
    if errors:
        print(f"❌ ERREUR: {len(errors)} tickets avec < 2 vérifications:")
        for err in errors[:10]:
            print(f"  - {err}")
        return False
    else:
        print(f"✓ Vérifications: toutes >=2 (min={min_verif})")
        return True

def check_no_em_dashes(tickets):
    """Vérifie l'absence de tirets cadratins ou demi-cadratins."""
    errors = []
    em_dash_pattern = re.compile(r'[—–]')  # U+2014 (em dash) et U+2013 (en dash)
    
    for tid, ticket in sorted(tickets.items()):
        # Vérifier dans tous les champs texte
        all_text = str(ticket.get('contexte', '')) + str(ticket.get('objectif', ''))
        all_text += ' '.join(ticket.get('taches', []))
        all_text += ' '.join(ticket.get('criteres', []))
        all_text += ' '.join(ticket.get('verification', []))
        all_text += str(ticket.get('hors_perimetre', ''))
        
        if em_dash_pattern.search(all_text):
            errors.append(f"{tid}: contient tiret cadratin — ou demi-cadratin –")
    
    if errors:
        print(f"❌ ERREUR: {len(errors)} tickets avec tirets cadratins:")
        for err in errors[:10]:
            print(f"  - {err}")
        return False
    else:
        print(f"✓ Tirets: aucun tiret cadratin ou demi-cadratin trouvé")
        return True

def check_dependencies(tickets):
    """Vérifie que toutes les dépendances existent."""
    errors = []
    all_ids = set(tickets.keys())
    
    for tid, ticket in sorted(tickets.items()):
        deps = ticket.get('dependances', [])
        for dep in deps:
            if dep not in all_ids:
                errors.append(f"{tid}: dépendance invalide '{dep}'")
    
    if errors:
        print(f"❌ ERREUR: {len(errors)} dépendances invalides:")
        for err in errors:
            print(f"  - {err}")
        return False
    else:
        print(f"✓ Dépendances: toutes valides")
        return True

def check_cycles(tickets):
    """Vérifie qu'il n'y a pas de cycles dans les dépendances."""
    graph = defaultdict(list)
    for tid, ticket in tickets.items():
        for dep in ticket.get('dependances', []):
            graph[tid].append(dep)
    
    visited = set()
    rec_stack = set()
    cycles_found = []
    
    def dfs(node, path):
        visited.add(node)
        rec_stack.add(node)
        path.append(node)
        
        for neighbor in graph.get(node, []):
            if neighbor not in visited:
                if dfs(neighbor, path[:]):
                    return True
            elif neighbor in rec_stack:
                cycle_start = path.index(neighbor)
                cycle = path[cycle_start:] + [neighbor]
                cycles_found.append(' -> '.join(cycle))
                return True
        
        rec_stack.remove(node)
        return False
    
    for tid in tickets.keys():
        if tid not in visited:
            dfs(tid, [])
    
    if cycles_found:
        print(f"❌ ERREUR: {len(cycles_found)} cycles détectés:")
        for cycle in cycles_found[:5]:
            print(f"  - {cycle}")
        return False
    else:
        print(f"✓ Cycles: aucun détecté")
        return True

def check_index_coherence(tickets, index):
    """Vérifie cohérence avec _index.csv."""
    if not index:
        print("⊘ _index.csv absent, cohérence non vérifiée")
        return True
    
    errors = []
    
    for tid in sorted(tickets.keys()):
        if tid not in index:
            errors.append(f"{tid}: absent de _index.csv")
            continue
        
        ticket = tickets[tid]
        idx_row = index[tid]
        
        if ticket.get('titre', '') != idx_row.get('titre', ''):
            errors.append(f"{tid}: titre différent (_index.csv vs YAML)")
        
        if ticket.get('estimation', '') != idx_row.get('estimation', ''):
            errors.append(f"{tid}: estimation différente")
    
    if errors:
        print(f"❌ ERREUR: {len(errors)} incohérences avec _index.csv:")
        for err in errors[:10]:
            print(f"  - {err}")
        return False
    else:
        print(f"✓ Cohérence _index.csv: OK")
        return True

def main():
    print("=" * 60)
    print("VÉRIFICATION BACKLOG PULMOAI (nouvelle structure)")
    print("=" * 60)
    print()
    
    print("Chargement tickets YAML...")
    tickets = load_tickets()
    print(f"→ {len(tickets)} tickets chargés\n")
    
    print("Chargement _index.csv...")
    index = load_index_csv()
    print(f"→ {len(index)} entrées\n")
    
    print("=" * 60)
    print("TESTS")
    print("=" * 60)
    
    results = []
    results.append(check_count(tickets))
    results.append(check_structure(tickets))
    results.append(check_taches(tickets))
    results.append(check_criteres(tickets))
    results.append(check_verification(tickets))
    results.append(check_no_em_dashes(tickets))
    results.append(check_dependencies(tickets))
    results.append(check_cycles(tickets))
    results.append(check_index_coherence(tickets, index))
    
    print()
    print("=" * 60)
    print("RÉSULTAT")
    print("=" * 60)
    
    if all(results):
        print("✅ SUCCÈS: Tous les tests passent.")
        return 0
    else:
        failed = sum(1 for r in results if not r)
        print(f"❌ ÉCHEC: {failed} test(s) échoué(s).")
        return 1

if __name__ == '__main__':
    exit(main())

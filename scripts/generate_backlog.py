#!/usr/bin/env python3
"""
Génère docs/backlog.csv depuis les fichiers YAML (nouvelle structure).
Format UTF-8 avec point-virgule, listes jointes par " | ".
"""
import yaml
import csv
from pathlib import Path

TICKETS_DIR = Path(__file__).parent.parent / "docs" / "tickets"
NB_TICKETS = len(list(TICKETS_DIR.glob("PULMO-*.yaml")))
OUTPUT_CSV = Path(__file__).parent.parent / "docs" / "backlog.csv"

def load_tickets():
    """Charge tous les tickets YAML triés par numéro."""
    tickets = []
    for i in range(1, NB_TICKETS + 1):
        ticket_file = TICKETS_DIR / f"PULMO-{i:03d}.yaml"
        if not ticket_file.exists():
            print(f"ERREUR: {ticket_file} manquant")
            continue
        with open(ticket_file, 'r', encoding='utf-8') as f:
            ticket = yaml.safe_load(f)
            tickets.append(ticket)
    return tickets

def generate_csv(tickets):
    """Génère backlog.csv avec la nouvelle structure."""
    rows = []
    for ticket in tickets:
        row = {
            'id': ticket['id'],
            'titre': ticket.get('titre', ''),
            'epic': ticket.get('epic', ''),
            'contexte': ticket.get('contexte', '').strip().replace('\n', ' '),
            'objectif': ticket.get('objectif', '').strip().replace('\n', ' '),
            'taches': ' | '.join(ticket.get('taches', [])),
            'criteres': ' | '.join(ticket.get('criteres', [])),
            'verification': ' | '.join(ticket.get('verification', [])),
            'dependances': ','.join(ticket.get('dependances', [])),
            'estimation': ticket.get('estimation', ''),
            'priorite': ticket.get('priorite', ''),
            'jalon': ticket.get('jalon', '')
        }
        rows.append(row)
    
    return rows

def main():
    print("Chargement des tickets YAML...")
    tickets = load_tickets()
    print(f"✓ {len(tickets)} tickets chargés")
    
    print("Génération backlog.csv...")
    csv_rows = generate_csv(tickets)
    
    fieldnames = [
        'id', 'titre', 'epic', 'contexte', 'objectif', 'taches',
        'criteres', 'verification', 'dependances', 'estimation',
        'priorite', 'jalon'
    ]
    
    with open(OUTPUT_CSV, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter=';')
        writer.writeheader()
        writer.writerows(csv_rows)
    
    print(f"✓ {OUTPUT_CSV} créé ({len(csv_rows)} lignes)")
    print("\n✅ Génération backlog.csv terminée.")

if __name__ == '__main__':
    main()

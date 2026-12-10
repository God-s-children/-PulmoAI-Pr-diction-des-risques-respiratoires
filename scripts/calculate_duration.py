#!/usr/bin/env python3
"""
Calcule la durée totale du backlog PulmoAI : S=8h, M=16h, L=32h, MVP seul et MVP+POST, avec marge 30%.
"""
import csv
from pathlib import Path

INDEX_CSV = Path(__file__).parent.parent / "docs" / "tickets" / "_index.csv"

ESTIMATIONS = {
    'S': 8,
    'M': 16,
    'L': 32
}

def calculate():
    mvp_hours = 0
    post_hours = 0
    mvp_count = 0
    post_count = 0
    
    with open(INDEX_CSV, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            est = row['estimation']
            prio = row['priorite']
            hours = ESTIMATIONS.get(est, 0)
            
            if prio == 'MVP':
                mvp_hours += hours
                mvp_count += 1
            elif prio == 'POST':
                post_hours += hours
                post_count += 1
    
    total_hours = mvp_hours + post_hours
    
    # Avec marge 30%
    mvp_with_margin = mvp_hours * 1.3
    total_with_margin = total_hours * 1.3
    
    # Conversion semaines (20h/semaine)
    mvp_weeks = mvp_hours / 20
    mvp_weeks_margin = mvp_with_margin / 20
    total_weeks = total_hours / 20
    total_weeks_margin = total_with_margin / 20
    
    print("=" * 60)
    print("CALCUL DURÉE BACKLOG PULMOAI")
    print("=" * 60)
    print()
    print(f"Estimation: S = {ESTIMATIONS['S']}h, M = {ESTIMATIONS['M']}h, L = {ESTIMATIONS['L']}h")
    print()
    print("--- MVP SEUL ---")
    print(f"Tickets MVP: {mvp_count}")
    print(f"Durée brute: {mvp_hours}h = {mvp_weeks:.1f} semaines (@20h/sem)")
    print(f"Avec marge 30%: {mvp_with_margin:.0f}h = {mvp_weeks_margin:.1f} semaines")
    print()
    print("--- POST-MVP ---")
    print(f"Tickets POST: {post_count}")
    print(f"Durée: {post_hours}h = {post_hours/20:.1f} semaines")
    print()
    print("--- TOTAL ---")
    print(f"Tickets total: {mvp_count + post_count}")
    print(f"Durée brute: {total_hours}h = {total_weeks:.1f} semaines")
    print(f"Avec marge 30%: {total_with_margin:.0f}h = {total_weeks_margin:.1f} semaines")
    print()
    print("=" * 60)

if __name__ == '__main__':
    calculate()

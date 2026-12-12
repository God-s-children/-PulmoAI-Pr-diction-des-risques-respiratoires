# Niveau de référence des prédictions DLNM

Document produit par `Rscript src/models/dlnm_predict.R` (ticket PULMO-028). Ne pas modifier à la main.

Avec une spline sur l'exposition, un effet DLNM se lit toujours par rapport à un niveau de référence
(argument `cen` de `dlnm::crosspred`) : l'effet vaut 1 (multiplicateur) à ce niveau. Pour que les courbes
des 8 départements soient comparables et puissent être combinées par méta-analyse, la référence est
**la même pour tous les départements**.

**Choix** : le 5e centile régional de chaque polluant, calculé sur les 2472 semaines × départements de `data/dlnm/dept_*.csv` (2021-W01 à 2026-W49). C'est un niveau bas mais observé partout : les effets se lisent comme l'excès de risque par rapport à une semaine peu polluée de la région, sans extrapoler la spline hors des données.

| Polluant | Référence (5e centile régional, µg/m³) | Plage observée | Médiane | Valeur guide OMS 2021 | Dans la plage observée |
|---|---|---|---|---|---|
| PM2.5 | 4,3 | 3,3 à 28,7 | 7,9 | 5,0 | oui |
| NO2 | 5,2 | 2,3 à 46,9 | 13,0 | 10,0 | oui |
| O3 | 23,8 | 7,9 à 101,3 | 54,6 | pas de valeur annuelle | sans objet |

Les valeurs guides annuelles de l'OMS (2021) sont de 5 µg/m³ pour les PM2.5 et 10 µg/m³ pour le NO2 ;
l'OMS ne fixe pas de valeur annuelle pour l'ozone (seulement une valeur de pic saisonnier). Quand la
valeur guide tombe dans la plage observée, une analyse complémentaire avec cette référence reste
possible ; elle n'est pas faite ici, le 5e centile régional étant la référence du projet.

Les valeurs sont écrites dans `config/config.yaml` (`dlnm.cen`), où les lisent les scripts suivants
(PULMO-029 pour les multiplicateurs, méta-analyse).


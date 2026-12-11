# Décision : source et usage des concentrations de pollen

- **Ticket** : PULMO-077 (#77)
- **Date** : 11/12/2026
- **Statut** : source retenue (CAMS, prévisions à J0), disponibilité vérifiée le 11/12/2026 par `scripts/explore_pollen.py` (résumé : `data/api_tests/pollen_structure.json`)
- **Usage dans les modèles** : **analyse de sensibilité (PULMO-031)**, pas le modèle principal du DLNM (PULMO-027), car environ la moitié des semaines d'étude n'ont pas de pollen

## 1. Besoin

Les pollens de graminées et de bouleau déclenchent des crises d'asthme au printemps et au début de l'été, quand l'ozone est aussi élevé. Sans variable de pollen, une partie de leur effet risque d'être attribuée à l'ozone. Il faut une concentration en grains/m³ par département et par semaine ISO, sur la période d'étude 2021-W01 à 2026-W49.

## 2. Ce que propose CAMS (vérifié le 11/12/2026)

| Produit de l'Atmosphere Data Store | Pollen ? | Résultat de l'exploration |
|---|---|---|
| Réanalyses européennes (`cams-europe-air-quality-reanalyses`), validée et intermédiaire | **Non** | Les 7 espèces refusées (« not a valid combination ») ; la liste des variables du jeu ne contient que des polluants |
| Prévisions européennes (`cams-europe-air-quality-forecasts`), type `analysis` | **Non** | Refusé pour les graminées, en pleine saison (14/05/2026) |
| Prévisions européennes, type `forecast` | **Oui** | Accepté pour 6 espèces ; archive glissante de 3 ans |

Le pollen n'est donc disponible que dans les prévisions. Le projet prend, pour chaque jour, le run du modèle d'ensemble lancé à 00 h UTC et ses échéances 0 à 23 h : ce sont les heures de la journée elle-même (« J0 »), la meilleure estimation que CAMS fournisse de ce jour.

### Espèces

| Variable ADS | Variable netCDF | Colonne du projet | Disponible |
|---|---|---|---|
| `alder_pollen` | `apg_conc` | `pollen_aulne` | oui |
| `birch_pollen` | `bpg_conc` | `pollen_bouleau` | oui |
| `grass_pollen` | `gpg_conc` | `pollen_graminees` | oui |
| `mugwort_pollen` | `mpg_conc` | `pollen_armoise` | oui |
| `olive_pollen` | `opg_conc` | `pollen_olivier` | oui (quasi nul en Île-de-France) |
| `ragweed_pollen` | `rwpg_conc` | `pollen_ambroisie` | oui (quasi nul en mai, saison en août-septembre) |
| `hazel_pollen` | — | — | **non** : refusé par l'ADS |

Toutes les concentrations sont en **grains/m³**. `pollen_total` est la somme des 6 espèces. Exemple du 14/05/2026 : graminées de 0,03 à 14,6 grains/m³ selon la maille et l'heure, bouleau au plus 0,2.

### Années disponibles

| Date testée | Résultat |
|---|---|
| 15/05/2023 | refusé (hors archive) |
| 15/12/2023 | accepté |
| 14/05/2024 | accepté |
| 14/05/2026 | accepté |

L'archive couvre les **3 dernières années** et recule d'un jour chaque jour. Au 11/12/2026, elle commence vers le 12/12/2023. Les années **2020 à 2022 et presque toute 2023 ne sont pas disponibles** dans CAMS.

### Grille et résolution

- Grille régulière de **0,1°** (environ 10 km × 7 km), 12 × 22 mailles sur la zone 48,1–49,3 °N et 1,4–3,6 °E (centres de 48,15 à 49,25 °N et de 1,45 à 3,55 °E), la même que pour la pollution CAMS (PULMO-009).
- Pas horaire ; moyenne journalière sur le jour UTC si au moins 18 heures sont présentes, puis moyenne hebdomadaire ISO (lundi au dimanche) si au moins 4 jours sont présents.
- Passage au département : moyenne des mailles pondérée par leur part de surface dans le département, comme pour la météo (PULMO-010) et la pollution (`src/processing/ponderation.py`).

## 3. Alternatives pour les années manquantes

- **Réseau national de surveillance aérobiologique (RNSA)** : comptes polliniques mesurés par capteurs, dont plusieurs en Île-de-France, sur toute la période. Les données ne sont pas ouvertes : elles s'obtiennent sur demande auprès du RNSA, et le projet n'a pas d'accord à ce jour. À solliciter si le pollen doit entrer dans le modèle principal ; la source et le format devront alors être documentés ici.
- **Bulletins et indices de risque allergique** (RNSA, Atmo, Airparif) : hors périmètre du ticket, ce sont des indices et non des concentrations.
- **Aucune imputation** des années 2021 à 2023 : un pollen reconstruit (moyenne saisonnière des années disponibles, par exemple) n'apporterait pas d'information sur les variations interannuelles et biaiserait l'ajustement de l'ozone.

**Décision** : CAMS seul ; les semaines hors de l'archive restent manquantes (NaN).

## 4. Usage dans les modèles

La part de valeurs manquantes de `pollen_total` sur 2021-W01 à 2026-W49 (309 semaines) est calculée par `src/processing/aggregate_pollen.py` et écrite dans `logs/aggregate_pollen.log` (`part_manquante_pollen_total`).

Résultat du téléchargement du 11/12/2026 :

| Mesure | Valeur |
|---|---|
| Jours reçus | 12/12/2023 au 06/12/2026, 264 mailles, 1 728 144 lignes |
| Semaines couvertes | 156 sur 309 (2023-W50 à 2026-W49), pour les 8 départements |
| Part manquante de `pollen_total` | **49,5 %** (2021-W01 à 2023-W49) |
| Maximum hebdomadaire départemental, graminées | 55,8 (2024), 80,8 (2025), 80,2 (2026) grains/m³ |
| Maximum hebdomadaire départemental, bouleau | 74,2 (2024), 197,9 (2025), 82,9 (2026) grains/m³ |
| Maximum de `pollen_total` | 198,8 grains/m³ ; valeurs au-delà du 99,9e centile listées dans le journal |
| Valeurs négatives | aucune dans la sortie |

Le seuil fixé par le ticket est de 10 %. Le pollen **n'entre donc pas dans le modèle principal du DLNM** (PULMO-027). Il est utilisé en **analyse de sensibilité** (PULMO-031) : réajustement du modèle sur les semaines où le pollen existe (fin 2023 à 2026), avec et sans `pollen_total` (ou graminées et bouleau séparément), pour vérifier que l'effet estimé de l'ozone ne change pas de façon importante. Si la part manquante calculée change (téléchargement plus tardif, autre source), la décision suit la règle du ticket : sous 10 %, modèle principal.

## 5. Limites

1. **Prévision et non réanalyse.** Le ticket visait des concentrations observées ou réanalysées. CAMS n'en publie pas pour le pollen : l'échéance J0 est une simulation (émissions estimées à partir de la phénologie et de la météo, puis transport), sans recalage sur les comptes polliniques mesurés à notre connaissance. Les valeurs peuvent s'écarter des comptes du RNSA, notamment pour le début et la fin des saisons.
2. **Archive glissante.** Chaque jour, le jour le plus ancien disparaît. Le cache mensuel `data/raw/pollen/cams/<AAAA-MM>.csv` conserve ce qui a été téléchargé : il ne doit pas être supprimé. `--forcer` ne retélécharge pas les mois déjà sortis de l'archive.
3. **Couverture courte.** Environ 3 saisons polliniques (2024, 2025, 2026), ce qui limite la puissance de l'analyse de sensibilité.
4. **Noisetier absent**, olivier et ambroisie quasi nuls en Île-de-France : `pollen_total` est dominé par les graminées et le bouleau.
5. **Changements de modèle.** Les versions du modèle d'ensemble CAMS évoluent ; une rupture de série est possible entre années.

6. **Durée.** Le ticket prévoyait moins de 30 minutes. Le 11/12/2026, chaque mois (une seule requête pour les 6 espèces, 4,6 Mo) a attendu environ 7 minutes dans la file de l'ADS, avec des délais dépassés côté serveur : le premier téléchargement complet a pris plus de 4 heures. Grâce au cache mensuel, les exécutions suivantes ne demandent que le mois en cours, en quelques minutes.

## 6. Reproduction

```powershell
python src/ingestion/fetch_pollen.py --config config/config.yaml
python src/processing/aggregate_pollen.py --config config/config.yaml
```

Prérequis : licence du jeu `CAMS European air quality forecasts` acceptée et clé dans `~/.cdsapirc` (voir le README). La clé ne va jamais dans le dépôt.

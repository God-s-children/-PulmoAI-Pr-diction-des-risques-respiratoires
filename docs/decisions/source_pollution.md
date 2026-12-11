# Décision : source des concentrations de PM2.5, NO2 et O3

- **Ticket** : PULMO-009 (#9)
- **Date** : 10/12/2026
- **Statut** : source retenue (CAMS), accès vérifié le 10/12/2026 par `scripts/explore_cams.py`

## 1. Besoin

Le DLNM et les modèles prédictifs ont besoin, pour chacun des 8 départements d'Île-de-France et pour chaque semaine ISO de 2021-W01 à la dernière semaine publiée, de la **concentration** moyenne de PM2.5, de NO2 et d'O3 en µg/m³. Un indice de qualité de l'air (classes 1 à 6) ne convient pas : il est borné, non linéaire et ne permet pas d'estimer un effet pour 10 µg/m³.

## 2. Atmo Data (source envisagée par le ticket)

- **Nature des données** : d'après la notice technique officielle d'Atmo France (version mars 2024), Atmo Data agrège 5 flux sur 3 thèmes : **émissions**, **indice ATMO** (indice de qualité de l'air et ses sous-indices par classes) et **épisodes de pollution** prévus ou constatés. Aucun flux de concentrations mesurées n'y figure, bien que le communiqué de lancement de 2021 en ait annoncé un.
- **Accès** : l'API exige une inscription validée manuellement par l'équipe d'Atmo France. Le projet n'avait pas de compte au moment de la décision : l'API n'a donc pas été interrogée et aucun échantillon `atmo_sample.json` n'a été produit. La conclusion repose sur la documentation officielle.
- **Conclusion** : Atmo Data fournit des **indices**, pas des concentrations. Source écartée.

## 3. Autres sources examinées

| Source | Nature | Couverture | Raison de l'écart |
|---|---|---|---|
| Portail open data d'Airparif | Concentrations horaires mesurées aux stations (O3, NO2, PM10…) | Flux régionaux au standard national, historique limité (de l'ordre d'un an) | Historique insuffisant pour 2021–2026 ; stations PM2.5 absentes de plusieurs départements |
| LCSQA, data.gouv.fr (« temps réel ») | Concentrations horaires brutes, toutes stations françaises | Profondeur d'historique non documentée | Données non validées, volume et continuité incertains |
| Indice ATMO communal (data.gouv.fr) | Indice quotidien | 365 derniers jours | Indice, pas une concentration |

## 4. Source retenue : CAMS (Copernicus Atmosphere Monitoring Service)

| Période | Produit CAMS (Atmosphere Data Store) | Particularité |
|---|---|---|
| 2021 à 2024 | Réanalyse européenne **validée** (`cams-europe-air-quality-reanalyses`, `validated_reanalysis`) | Observations validées de l'Agence européenne pour l'environnement |
| 2025 | Réanalyse européenne **intermédiaire** (`interim_reanalysis`) | Publiée l'année suivante à partir d'observations non validées |
| 2026 | **Analyses** quotidiennes du produit de prévision (`cams-europe-air-quality-forecasts`, `type = analysis`) | Archive glissante de 3 ans, même grille |

- **Nature** : concentrations modélisées en µg/m³ au niveau du sol, médiane d'un ensemble de modèles de qualité de l'air qui assimilent les mesures des stations européennes, dont celles d'Airparif.
- **Résolution spatiale** : grille régulière de 0,1° (environ 10 km × 7 km à la latitude de Paris).
- **Résolution temporelle** : horaire ; le projet calcule la moyenne journalière (jour UTC), puis la moyenne hebdomadaire.
- **Accès** : gratuit, compte ECMWF et acceptation des licences CAMS ; clé d'API stockée hors du dépôt dans le fichier `.cdsapirc` du dossier personnel.

### Passage de la grille au département

Chaque maille reçoit, pour chaque département, un poids égal à la part de sa surface comprise dans le département (estimée sur 10 × 10 points par maille, contours Etalab simplifiés à 1 km), multipliée par le cosinus de la latitude. La moyenne départementale d'un jour est la moyenne pondérée des mailles disponibles. Si la pondération échoue pour un département, le script se replie sur la moyenne simple des mailles dont le centre est dans le département, ou sur la maille la plus proche, et le journalise.

### Limites

1. **Concentrations de fond modélisées** : une maille de 10 km lisse les pics de proximité routière. L'exposition estimée est celle de la population en situation de fond, pas celle des riverains des grands axes. Le NO2, très lié au trafic, est le plus concerné.
2. **Paris** (105 km²) ne couvre qu'une à trois mailles, partagées avec les Hauts-de-Seine, la Seine-Saint-Denis et le Val-de-Marne : les séries de la petite couronne seront fortement corrélées entre elles.
3. **Trois produits successifs** (validé, intermédiaire, analyse) : de légères ruptures de niveau sont possibles en 2025 et en 2026. La colonne `source` du fichier brut permet de les contrôler, et une analyse de sensibilité restreinte à 2021–2024 est recommandée (PULMO-027).
4. **Jour UTC** : les moyennes journalières portent sur 00 h–24 h UTC, soit 01 h–01 h ou 02 h–02 h en heure de Paris ; l'effet sur une moyenne hebdomadaire est négligeable.
5. **Volume** : la réanalyse est livrée par mois et par polluant. Si l'ADS n'accepte pas de zone pour ce produit, chaque fichier couvre toute l'Europe ; le premier téléchargement est alors long (exclu de la limite de 15 minutes du ticket) et le script ne conserve que les mailles de l'Île-de-France.

## 5. Mesures de l'exploration du 10/12/2026

Résumé complet : `data/api_tests/cams_structure.json`.

| Requête (NO2, zone 49,3 N / 1,4 E / 48,1 N / 3,6 E) | Résultat |
|---|---|
| Réanalyse validée, janvier 2024 | Acceptée **avec la zone** (le formulaire web ne la propose pas, l'API l'accepte) : 859 Ko, 80 s d'attente |
| Analyses, 7 et 8 décembre 2026 | Acceptée : 53 Ko, 37 s |
| Analyses, 4 et 5 janvier 2021 | Refusée (« not a valid combination ») : hors de l'archive glissante de 3 ans, d'où la réanalyse pour 2021–2025 |

| | Réanalyse | Analyses |
|---|---|---|
| Variable | `no2` (dimensions time, lat, lon) | `no2_conc` (time, level, latitude, longitude) |
| Temps | dates horaires, 744 pas pour janvier 2024 | heures écoulées depuis la date de l'attribut `ANALYSIS` (0 à 47) |
| Grille | 12 × 22 mailles, centres de 48,15 à 49,25 N et de 1,45 à 3,55 E | identique (latitudes décroissantes) |
| Unité | µg/m3 | µg/m3 |

Contrôle sur janvier 2024 (NO2, moyenne du mois) : 30,6 µg/m³ à Paris, de 24,8 à 26,6 en petite couronne et de 12,1 à 16,3 en grande couronne, gradient conforme à la répartition connue du NO2. Les 8 départements sont pondérés par surface sans repli ; Paris recouvre 3 mailles, la Seine-et-Marne 96.

### Premier téléchargement complet (10/12/2026)

- Durée : 1 h 38, en 40 morceaux. L'ADS refuse pour sa limite de coût une année de 3 polluants, même limitée à l'Île-de-France ; le script a découpé automatiquement jusqu'à 1 polluant × 6 mois pour la réanalyse et 1 polluant × 1 trimestre pour les analyses.
- Produits obtenus : réanalyse validée du 04/01/2021 au 31/12/2024, réanalyse intermédiaire pour 2025 (la validée 2025 n'est pas encore publiée), analyses du 01/01/2026 au 06/12/2026.
- 1 713 096 valeurs journalières (264 mailles × 3 polluants × 2 163 jours), couverture journalière de 100 % pour chaque polluant et chaque département.
- Moyennes 2021–2026 après agrégation : NO2 de 8,2 µg/m³ (77) à 22,4 µg/m³ (75) ; PM2.5 de 8,3 à 10,0 µg/m³ ; O3 de 50,0 (75) à 56,7 µg/m³ (78), plus bas au centre où le NO2 consomme l'ozone, ce qui est attendu.

**Conséquences pour `src/ingestion/fetch_atmo.py`** : une requête par année de réanalyse et par trimestre d'analyses, découpée automatiquement quand l'ADS la juge trop grande, chaque morceau reçu étant conservé pour reprendre après une interruption ; cache par période, seule la période en cours étant redemandée ; repli automatique validée → intermédiaire → analyses, journalisé ; moyenne journalière calculée si au moins 18 heures sur 24 sont disponibles.

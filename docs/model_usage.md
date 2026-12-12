# Utiliser le modèle XGBoost de PulmoAI

Guide du ticket PULMO-040. Le modèle `models/xgboost_v1.pkl` prévoit, pour un département d'Île-de-France, le taux de passages aux urgences pour asthme de la semaine *t*, pour 100 000 passages toutes causes. Ses métadonnées sont dans `models/xgboost_v1_metadata.json`, et la définition de la tâche dans `docs/ml_tache_prevision.md`.

## Produire le fichier

```bash
python src/models/split_data.py        # PULMO-035 : jeux d'entraînement et de test
python src/models/optimize_xgboost.py  # PULMO-038 : modèle optimisé
python src/models/evaluate_xgboost.py  # PULMO-039 : validation
python src/models/export_model.py      # PULMO-040 : xgboost_v1.pkl et ses métadonnées
```

Les fichiers de `models/` ne sont pas versionnés : ils se régénèrent avec ces commandes.

## Ce que le modèle attend

Une ligne par département et par semaine, avec exactement les colonnes de la liste `features` des métadonnées, dans cet ordre. Les valeurs sont des nombres à virgule. Il y a 52 colonnes :

- **Taux passés** : `taux_asthme_lag1` à `taux_asthme_lag4`, soit les taux des 4 semaines précédentes du même département.
- **Expositions** : `pm25_lag0` à `pm25_lag4`, et de même `no2`, `o3`, `temperature` et `humidity`. `lag0` est la semaine *t* elle-même : en vraie prévision, il faut y mettre une prévision de qualité de l'air et de météo.
- **Infections et pollen** : `ira_lag0`, `ira_lag1`, `pollen_lag0`, `pollen_lag1`. Le pollen peut rester vide (NaN).
- **Moyennes mobiles** : `pm25_ma2`, `pm25_ma4`, et de même `no2` et `o3`. Ce sont les moyennes des 2 ou 4 dernières semaines, semaine *t* comprise.
- **Saison et calendrier** : `week_of_year_sin` et `week_of_year_cos` (sinus et cosinus de 2π × numéro de semaine / 52,18), `vacances`, `ferie` et `periode_covid`, qui valent 0 ou 1.
- **Département** : `dep_75` à `dep_95`, avec 1 pour le département de la ligne et 0 pour les autres.

Aucune normalisation n'est appliquée : les arbres de décision n'en ont pas besoin.

## Exemple complet

```python
import json
import math
import pickle

import numpy as np
import pandas as pd

with open("models/xgboost_v1.pkl", "rb") as f:
    modele = pickle.load(f)
with open("models/xgboost_v1_metadata.json", encoding="utf-8") as f:
    meta = json.load(f)

# Prévision pour Paris, semaine 2026-W50. Valeurs connues ou prévues (exemple).
taux_passes = [1510.0, 1460.0, 1390.0, 1320.0]          # semaines t-1, t-2, t-3, t-4
expositions = {                                          # semaines t, t-1, ..., t-4
    "pm25": [11.2, 9.8, 8.7, 10.4, 7.9],
    "no2": [19.5, 17.0, 15.8, 18.1, 14.2],
    "o3": [38.0, 41.5, 44.0, 40.2, 47.3],
    "temperature": [5.1, 6.3, 7.9, 8.4, 9.0],
    "humidity": [86.0, 84.5, 83.0, 85.2, 81.0],
}
ligne = {f"taux_asthme_lag{k}": taux_passes[k - 1] for k in range(1, 5)}
for nom, valeurs in expositions.items():
    for k in range(5):
        ligne[f"{nom}_lag{k}"] = valeurs[k]
for nom in ("pm25", "no2", "o3"):
    ligne[f"{nom}_ma2"] = float(np.mean(expositions[nom][:2]))
    ligne[f"{nom}_ma4"] = float(np.mean(expositions[nom][:4]))
ligne.update({"ira_lag0": 310.0, "ira_lag1": 280.0, "pollen_lag0": np.nan, "pollen_lag1": np.nan})
semaine = 50
ligne["week_of_year_sin"] = math.sin(2 * math.pi * semaine / 52.18)
ligne["week_of_year_cos"] = math.cos(2 * math.pi * semaine / 52.18)
ligne.update({"vacances": 0.0, "ferie": 0.0, "periode_covid": 0.0})
for dep in ["75", "77", "78", "91", "92", "93", "94", "95"]:
    ligne[f"dep_{dep}"] = 1.0 if dep == "75" else 0.0

x = pd.DataFrame([ligne])[meta["features"]].astype(float)  # ordre des colonnes imposé
y_log = modele.predict(x)                                  # échelle log(taux + 1)
taux = float(np.exp(y_log[0]) - 1)                         # transformation inverse
print(f"Taux prévu : {taux:.0f} passages pour asthme pour 100 000 passages")
```

Pour un fichier déjà préparé par le pipeline, comme `data/models/test.csv`, la fonction `tx.matrice` de `src/models/train_xgboost.py` construit la même matrice :

```python
from src.models import train_xgboost as tx

test = pd.read_csv("data/models/test.csv", dtype={"departement": str, "semaine": str})
taux = np.exp(modele.predict(tx.matrice(test, meta["features"]))) - 1
```

## Interpréter le résultat

- **Unité.** La prédiction est un taux pour 100 000 passages aux urgences, toutes causes confondues. Ce n'est ni un nombre de patients ni un taux rapporté à la population. 1 500 signifie que 1,5 % des passages de la semaine sont dus à l'asthme.
- **Précision.** Sur le jeu de test (2025-W01 à 2026-W49), l'erreur absolue moyenne est indiquée dans `metriques.test.MAE` des métadonnées, d'environ 230 pour 100 000 passages, et le R² vaut environ 0,65. Une prévision de 1 500 se lit donc comme « entre 1 300 et 1 700 environ », pas comme une valeur exacte.
- **Pics épidémiques.** Le modèle sous-estime les semaines exceptionnelles (taux au-delà de 3 000) et réagit avec une semaine de retard aux débuts et aux fins d'épidémie : ses résidus restent autocorrélés au retard 1 dans plusieurs départements (docs/xgboost_evaluation.md).
- **Variance non constante.** Les erreurs grandissent avec le niveau prédit (test de Breusch et Pagan, PULMO-039). Un intervalle de prévision doit être plus large pour les taux élevés.
- **Pas de lecture causale.** Les polluants servent de prédicteurs. Leur poids dans le modèle ne mesure pas leur effet sur la santé, comme le montrent les analyses DLNM (docs/rapport_dlnm.pdf).
- **Expositions de la semaine *t*.** Le modèle a été évalué avec les concentrations observées de la semaine *t*. En vraie prévision, avec des concentrations prévues, l'erreur sera plus grande.

## Vérifier un fichier exporté

```bash
python -c "import pickle, time; t = time.time(); import xgboost; xgboost.Booster(); print('Import et initialisation de xgboost en', round(time.time() - t, 2), 's'); t0 = time.time(); m = pickle.load(open('models/xgboost_v1.pkl', 'rb')); print('Modèle chargé en', round(time.time() - t0, 3), 's')"
```

La lecture du modèle prend quelques millisecondes. Le démarrage de `xgboost` dans un nouveau processus prend environ 4,5 s sous Windows : 2,1 s pour l'import, dont 1,4 s pour scikit-learn que `xgboost` importe lui-même, puis 2,4 s pour l'initialisation au premier modèle créé. Ce coût est payé une seule fois, au démarrage de l'interface de programmation ou du tableau de bord : chargez donc le modèle une fois au démarrage, pas à chaque requête. Le script d'export refuse un chargement de 2 secondes ou plus une fois `xgboost` importé, et vérifie une prédiction sur une ligne du jeu de test.

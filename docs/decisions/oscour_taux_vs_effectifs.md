# Décision méthodologique : taux ou effectifs de passages aux urgences pour asthme

- **Ticket** : PULMO-006 (#6)
- **Date** : 10/12/2026
- **Statut** : décidé pour le MVP
- **Données analysées** : jeu Odissé `asthme-passages-aux-urgences-et-actes-sos-medecins-dep`, extrait le 10/12/2026 par `scripts/explore_odisse.py` (8 départements d'Île-de-France, 9 888 lignes)
- **Preuves** : `data/api_tests/oscour_sample.json` (échantillon de 10 lignes), `data/api_tests/oscour_analyse.json` (résumé chiffré, non versionné), `docs/figures/oscour_log_taux_hist.png`

## 1. Question posée

Le choix du modèle du DLNM dépend de la nature de la variable à expliquer. Un modèle de Poisson avec décalage (offset) exige des effectifs et un dénominateur. Un modèle gaussien s'applique à un taux transformé. Il faut trancher avant de construire les modèles (PULMO-026 et PULMO-027).

## 2. Nature des données

Les champs réellement renvoyés par l'API sont : `semaine`, `date_complet`, `libgeo`, `reglib`, `sursaud_cl_age_gene`, `taux_passages_asthme_sau`, `taux_hospit_asthme_sau`, `taux_actes_asthme_sos`, `dep` et `reg`.

- `taux_passages_asthme_sau` est déclaré par Odissé comme « Taux de passages aux urgences pour asthme, pour 100 000 passages ». C'est donc un **taux pour 100000 passages** : le numérateur est le nombre de passages pour asthme, le **dénominateur est l'activité des urgences toutes causes confondues** du réseau OSCOUR® dans le département et la semaine, plus précisément le nombre total de passages pour lesquels au moins un diagnostic médical est renseigné, pour la même classe d'âge (description du jeu sur Odissé, consultée le 10/12/2026).
- Ce taux est une proportion multipliée par 100 000 : un taux de 1 400 signifie que 1,4 % des passages aux urgences sont dus à l'asthme.
- **Aucun champ ne fournit d'effectif** (nombre de passages pour asthme) **ni de dénominateur** (nombre total de passages). La recherche automatique de champs de type `nb`, `nombre`, `effectif` ou `total` dans le jeu renvoie une liste vide.
- Deux autres taux sont disponibles : `taux_hospit_asthme_sau` (hospitalisations après passage, pour 100 000 passages) et `taux_actes_asthme_sos` (actes SOS Médecins pour asthme, pour 100 000 actes, parfois vide).

## 3. Recherche d'un jeu complémentaire avec des effectifs

La recherche dans le catalogue Odissé (termes « asthme », « passages aux urgences », « oscour », « sursaud ») a renvoyé 50 jeux. Aucun ne fournit d'effectifs hebdomadaires de passages aux urgences ni le nombre total de passages par département :

- les jeux « Passages aux urgences et actes SOS Médecins » des autres pathologies (IRA, bronchiolite, grippe, allergie, etc.) et des niveaux France et Région publient eux aussi uniquement des taux ;
- `asthme-hospitalisations-departement` contient un champ `nombre`, mais il compte des hospitalisations (PMSI), un autre indicateur, qui ne peut pas servir de dénominateur aux passages aux urgences ;
- les jeux « Pollution de l'air : impact sur la survenue de maladie » contiennent des nombres de cas attribuables issus d'évaluations d'impact, sans rapport avec un dénominateur hebdomadaire.

Les effectifs ne sont donc accessibles que sur demande à Santé publique France, dans le cadre d'une convention. Ces données ne pourraient pas être déployées sur un hébergement public gratuit.

## 4. Analyse préliminaire (classe « Tous âges », 8 départements)

Valeurs observées sur 2 472 semaines × départements (309 semaines par département, de 2021-S01 à 2026-S49, aucune valeur manquante) :

| Indicateur | Valeur observée |
|---|---|
| Médiane du taux | 1 395,9 pour 100 000 passages |
| Minimum / 5e centile | 202,7 / 608,3 |
| 95e centile / maximum | 2 631,6 / 5 493,6 |
| Part de zéros | 0 % |
| Médiane par département | de 1 048,7 (78) à 1 639,7 (93) |

**Test de Shapiro et Wilk sur log(taux+1)** (n = 2 472) : W = 0,9894, p = 1,4 × 10⁻¹². La normalité de la distribution marginale est **rejetée**. Asymétrie : −0,41 (queue à gauche) ; excès d'aplatissement : 0,24.

**Histogramme** (`docs/figures/oscour_log_taux_hist.png`) : distribution unimodale centrée vers 7,2, soit un taux d'environ 1 340, avec une queue à gauche modérée (semaines à faible taux) et peu de valeurs extrêmes à droite.

Lecture : avec 2 472 observations, le test détecte des écarts faibles. L'écart observé reste modeste (asymétrie inférieure à 0,5 en valeur absolue). Surtout, l'hypothèse de normalité du modèle gaussien porte sur les **résidus** une fois la saisonnalité, la tendance et les covariables prises en compte, et non sur la distribution brute. Elle sera vérifiée sur les résidus dans PULMO-027 (QQ-plot, autocorrélation). Si elle n'est pas satisfaisante, les analyses de sensibilité de la section 7 prennent le relais.

## 5. Décision pour le MVP

**Modèle gaussien sur log(taux+1)**, avec `taux` = `taux_passages_asthme_sau`, classe d'âge **« Tous âges »**, ajusté séparément pour chaque département (paramètre `family: gaussian` de `config/config.yaml`).

Justification :

1. Les effectifs et le dénominateur ne sont pas disponibles en données ouvertes (sections 2 et 3) : le modèle de Poisson avec décalage est impossible à ce stade.
2. La transformation logarithmique stabilise la variance d'un taux strictement positif et rend les effets multiplicatifs : exp(β) − 1 s'interprète comme une variation relative du taux.
3. Le modèle gaussien est compatible avec `dlnm::crossbasis` et `crosspred`, et cohérent avec le modèle XGBoost dont la cible est aussi log(taux_asthme + 1) (PULMO-037).

## 6. Justification de la constante ajoutée

La constante 1 n'est là que pour éviter log(0). Elle est négligeable car la médiane observée (1 395,9) est **environ 1 400 fois plus grande** que la constante, bien au-delà du seuil de 500 pour 100 000 fixé par le ticket :

- à la médiane, l'écart entre log(taux+1) et log(taux) vaut 1/1 396, soit 0,07 % ;
- même au minimum observé (202,7), l'écart reste de 0,5 % ;
- aucun zéro n'apparaît en « Tous âges ».

## 7. Analyses de sensibilité planifiées

Elles seront menées après les modèles principaux (PULMO-027), sur les mêmes cross-basis et les mêmes covariables, pour vérifier que les conclusions ne dépendent pas de la transformation :

1. **Régression quasi-binomiale** sur la proportion p = taux / 100 000 (`glm(..., family = quasibinomial(link = "logit"))`). Elle respecte la nature de proportion de la donnée et estime la surdispersion sans connaître le dénominateur.
2. **Régression bêta** avec le package R `betareg`, sur la même proportion p, qui est strictement comprise entre 0 et 1 en « Tous âges » (aucun zéro).

Critère de robustesse : les multiplicateurs cumulés sur 0 à 4 semaines (PULMO-029) doivent garder le même signe, et leurs intervalles de confiance doivent se recouvrir avec ceux du modèle principal.

## 8. Alternatives après le MVP

- **Effectifs avec un modèle de Poisson et un décalage** : si Santé publique France fournit les effectifs de passages pour asthme et le nombre total de passages, le modèle de référence deviendra un Poisson (ou quasi-Poisson) avec `offset(log(passages_totaux))`, selon la convention de Santé publique France pour les séries OSCOUR®. Ces données resteraient hors de tout déploiement public.
- **Classe « 00-14 ans »** : prévue après le MVP. Elle est complète (309 semaines par département, aucun zéro) et sa médiane est de 3 350,6 pour 100 000 passages, soit plus du double de « Tous âges ». La condition d'un effectif d'au moins 30 passages par semaine ne peut pas être vérifiée avec les seuls taux. Elle le sera avec les effectifs de la convention ; à défaut, la classe ne sera retenue que si l'analyse de sensibilité confirme la stabilité des estimations.
- **Classe « 65 ans ou plus »** : écartée, car 2,1 % des semaines ont un taux nul. Le logarithme y deviendrait sensible à la constante.

## 9. Conséquences pour les autres tickets

- **PULMO-005 (configuration)** : la série Odissé commence en 2021-S01. `periode.debut` passe de 2020-W01 à 2021-W01 dans `config/config.yaml` et `config.example.yaml`. L'entraînement couvre alors 2021-W01 à 2024-W52 (208 semaines) et le test 2025-W01 à 2026-W49 (101 semaines à ce jour).
- **PULMO-007 (ingestion)** : Odissé note les semaines `AAAA-Sww` (S pour semaine). Le script d'ingestion doit les convertir au format ISO `AAAA-Www` et contrôler la cohérence avec `date_complet` (lundi de la semaine).
- **PULMO-027 (modèles)** : diagnostic de normalité et d'autocorrélation des résidus obligatoire, avec renvoi vers la section 7 en cas d'écart important.

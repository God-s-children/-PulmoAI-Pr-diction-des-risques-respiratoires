# Sensibilité à la famille de distribution : quasi-binomiale et bêta

Document produit par `Rscript src/models/dlnm_alternative_families.R` (ticket PULMO-032). Ne pas modifier à la main.

Département test : 75 (Paris). Polluants : PM2.5, NO2 et O3.

## Pourquoi d'autres familles

Le taux d'asthme est un nombre de passages pour 100 000 passages aux urgences, donc une proportion
bornée entre 0 et 100 000. Le modèle principal le traite comme une variable continue après passage au
logarithme. Deux familles prennent en compte la nature de proportion : la quasi-binomiale et la bêta.

## Équations

Les trois modèles partagent les mêmes variables explicatives :
`cb.polluant + cb.temperature + ns(humidite, 3) + ns(temps, ddl) + ira_lag0 + vacances + ferie`,
où `cb.polluant` est la cross-basis du polluant (exposition linéaire, retards 0 à 4 semaines) et
`cb.temperature` celle de la température.

1. **Gaussien (modèle principal)** :
   `log(taux + 1) = beta0 + X beta + erreur`, erreur de loi normale de variance constante ;
   `glm(log(taux + 1) ~ cb.polluant + ..., family = gaussian())`.
2. **Quasi-binomial** :
   `logit(p) = beta0 + X beta`, avec p = taux / 100 000, variance = phi × p (1 - p) / n ;
   `glm(cbind(taux, 100000 - taux) ~ cb.polluant + ..., family = quasibinomial())`.
   Le paramètre de dispersion phi est estimé librement (surdispersion permise).
3. **Bêta** :
   `y = (taux + 0,01) / 100000,01`, y suit une loi bêta de moyenne mu et de précision phi,
   `logit(mu) = beta0 + X beta`, variance = mu (1 - mu) / (1 + phi) ;
   `betareg::betareg(y ~ cb.polluant + ..., link = "logit")`. Le décalage de 0,01 garantit une
   proportion strictement comprise entre 0 et 1, comme l'exige la loi bêta.

## Interprétation des coefficients

Le coefficient comparé est l'effet cumulé sur 0 à 4 semaines pour +10 µg/m³, sur l'échelle du lien.

- **Gaussien** : exp(coefficient) est un **multiplicateur de taux** (1,05 = taux plus élevé de 5 %).
- **Quasi-binomial** : exp(coefficient) est un **rapport de cotes** (odds ratio) de passage pour asthme.
  Comme la proportion est petite (environ 1,4 %), un rapport de cotes est très proche d'un multiplicateur
  de taux.
- **Bêta** : le coefficient agit sur le logit de la proportion moyenne ; il se lit comme un
  **changement de proportion**, soit p (1 - p) × coefficient au niveau moyen, exprimé ici en passages
  pour 100 000.

## Résultats

| Polluant | Gaussien | Quasi-binomial | Bêta | Écart quasi-binomial | Écart bêta | Changement bêta (pour 100 000) |
|---|---|---|---|---|---|---|
| PM2.5 | 0,312 (×1,366) | 0,329 (×1,390) | 0,335 (×1,398) | 5,6 % | 7,3 % | 460,2 |
| NO2 | 0,285 (×1,329) | 0,252 (×1,286) | 0,267 (×1,306) | -11,6 % | -6,2 % | 367,2 |
| O3 | -0,096 (×0,908) | -0,085 (×0,918) | -0,091 (×0,913) | 11,6 % | 6,0 % | -124,4 |

Proportion moyenne à Paris : 1,39 % ; dispersion quasi-binomiale : 60,6 à 63,5 ; précision bêta phi : 1763 à 1878.
Écart relatif maximal entre une famille alternative et le gaussien : 11,6 % (seuil de lecture : 20 %).

Les conclusions ne dépendent pas de la famille retenue : les trois modèles donnent des effets proches.

Les trois familles partagent la même spline du temps : la confusion saisonnière mise en évidence par
PULMO-031 (effets forts de PM2.5 et NO2, effet protecteur de l'ozone) se retrouve dans les trois ; ce
ticket ne mesure que la sensibilité à la famille, pas à la structure du modèle.

## Limites

- **Gaussien** : simple et robuste, mais approximatif ; il ignore que le taux est une proportion et
  suppose une variance constante sur l'échelle logarithmique.
- **Quasi-binomial** : adapté à une proportion avec surdispersion, mais le dénominateur fixe de
  100 000 est conventionnel (le vrai nombre de passages varie chaque semaine) et l'absence de
  vraisemblance interdit l'AIC.
- **Bêta** : plus précis pour une proportion continue, mais il exige une transformation plus
  complexe (décalage pour éviter 0 et 1), il est plus lent et ses coefficients sont moins intuitifs.
- **Un seul département** : la comparaison porte sur Paris ; elle n'est pas généralisée aux 8
  départements.

## Recommandation

Garder le modèle **gaussien** pour le produit minimal viable : il est simple, rapide, et ses
coefficients se lisent directement comme des multiplicateurs de taux. Utiliser les familles
quasi-binomiale et bêta en **analyse de sensibilité**, pour vérifier que les conclusions ne dépendent
pas de la famille retenue.


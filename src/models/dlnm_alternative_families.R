# Sensibilité à la famille de distribution : quasi-binomiale et bêta (ticket PULMO-032).
#
# Utilisation, depuis la racine du projet : Rscript src/models/dlnm_alternative_families.R
#
# Département test : Paris (75), pour PM2.5, NO2 et O3. Les trois familles partagent la même
# structure que le modèle principal (PULMO-027) : cross-basis du polluant, cross-basis de la
# température, humidité, spline du temps, infections respiratoires, vacances, jours fériés,
# pollen selon la règle des 10 %. Pour qu'un seul coefficient résume l'effet, l'exposition est
# linéaire (argvar = list(fun = "lin")), comme en PULMO-029 : le coefficient comparé est l'effet
# cumulé sur 0 à 4 semaines pour +10 µg/m³, sur l'échelle de la fonction de lien.
#   - gaussien : log(taux + 1), lien identité -> log du multiplicateur de taux ;
#   - quasi-binomial : cbind(taux, 100000 - taux), lien logit -> log du rapport de cotes ;
#   - bêta : (taux + 0,01) / 100000,01, lien logit -> log du rapport de cotes de la proportion.
# La proportion étant petite (environ 1,4 %), un logit et un logarithme varient presque de la même
# façon : les trois coefficients sont directement comparables.
#
# Sorties : models/dlnm_alternative_families.csv et docs/dlnm_alternative_families.md.

if (!exists("build_crossbasis", mode = "function")) {
  source(file.path("src", "models", "dlnm_crossbasis.R"))
}
if (!exists("ajuster_dlnm", mode = "function")) {
  source(file.path("src", "models", "dlnm_fit.R"))
}

DEPARTEMENT_TEST <- "75"
DENOMINATEUR <- 100000          # le taux est exprimé pour 100 000 passages
DECALAGE_BETA <- 0.01           # proportion bêta : (taux + 0,01) / 100000,01, strictement dans ]0, 1[
HAUSSE_FAMILLE <- 10

#' Termes communs aux trois familles (après le polluant).
termes_communs <- function(donnees) {
  termes <- c("cb_polluant", "cb_temperature", "splines::ns(humidity_mean, df = 3)",
              "splines::ns(time, df = df_temps)", "ira_lag0", "vacances", "ferie")
  if (inclure_pollen(donnees)) termes <- c(termes, "splines::ns(pollen_total, df = 3)")
  paste(termes, collapse = " + ")
}

#' Ajuste un modèle d'une famille donnée ("gaussien", "quasibinom" ou "beta") pour un polluant.
ajuster_famille <- function(donnees, polluant, cfg, famille) {
  env <- new.env(parent = globalenv())
  env$cb_polluant <- dlnm::crossbasis(donnees[[polluant]], lag = cfg$lags_max, argvar = list(fun = "lin"),
                                      arglag = list(fun = cfg$arglag_fun, degree = cfg$arglag_degree))
  env$cb_temperature <- build_crossbasis(donnees$temperature_mean, cfg)
  env$df_temps <- max(1, round(cfg$time_df_per_year * nrow(donnees) / SEMAINES_PAR_AN))
  droite <- termes_communs(donnees)
  donnees$echecs <- DENOMINATEUR - donnees$taux_asthme
  donnees$proportion <- (donnees$taux_asthme + DECALAGE_BETA) / (DENOMINATEUR + DECALAGE_BETA)
  modele <- switch(
    famille,
    gaussien = stats::glm(stats::as.formula(paste("log(taux_asthme + 1) ~", droite), env = env),
                          family = stats::gaussian(), data = donnees),
    quasibinom = stats::glm(stats::as.formula(paste("cbind(taux_asthme, echecs) ~", droite), env = env),
                            family = stats::quasibinomial(), data = donnees),
    beta = betareg::betareg(stats::as.formula(paste("proportion ~", droite), env = env), data = donnees,
                            link = "logit"),
    stop("famille inconnue : ", famille)
  )
  list(modele = modele, cb_polluant = env$cb_polluant, famille = famille)
}

#' Effet cumulé pour +10 µg/m³ sur l'échelle du lien, et son erreur standard.
effet_famille <- function(ajuste) {
  m <- ajuste$modele
  if (inherits(m, "betareg")) {
    coefs <- stats::coef(m, model = "mean")
    vc <- stats::vcov(m, model = "mean")
  } else {
    coefs <- stats::coef(m)
    vc <- stats::vcov(m)
  }
  indices <- grep("^cb_polluantv", names(coefs))
  if (length(indices) == 0 || anyNA(coefs[indices])) stop("coefficients du polluant absents : ", ajuste$famille)
  p <- dlnm::crosspred(ajuste$cb_polluant, coef = coefs[indices], vcov = vc[indices, indices, drop = FALSE],
                       model.link = "log", at = HAUSSE_FAMILLE, cen = 0)
  c(coef = unname(p$allfit[1]), se = unname(p$allse[1]))
}

#' Comparaison des trois familles pour un polluant.
comparer_familles <- function(donnees, nom, cfg) {
  ajustes <- lapply(c(gaussien = "gaussien", quasibinom = "quasibinom", beta = "beta"),
                    function(f) ajuster_famille(donnees, POLLUANTS[[nom]], cfg, f))
  convergence <- vapply(ajustes, function(a) isTRUE(a$modele$converged), logical(1))
  if (!all(convergence)) stop("modèle non convergé pour ", nom, " : ", toString(names(convergence)[!convergence]))
  effets <- lapply(ajustes, effet_famille)
  ecart <- function(f) 100 * (effets[[f]][["coef"]] - effets$gaussien[["coef"]]) / abs(effets$gaussien[["coef"]])
  ligne <- data.frame(
    polluant = nom,
    coef_gaussien = effets$gaussien[["coef"]], coef_quasibinom = effets$quasibinom[["coef"]],
    coef_beta = effets$beta[["coef"]],
    se_gaussien = effets$gaussien[["se"]], se_quasibinom = effets$quasibinom[["se"]], se_beta = effets$beta[["se"]],
    ecart_quasibinom_pct = ecart("quasibinom"), ecart_beta_pct = ecart("beta")
  )
  ligne$ecart_relatif_pct <- max(abs(c(ligne$ecart_quasibinom_pct, ligne$ecart_beta_pct)))
  ligne$dispersion_quasibinom <- summary(ajustes$quasibinom$modele)$dispersion
  ligne$phi_beta <- unname(stats::coef(ajustes$beta$modele, model = "precision"))
  ligne$converged <- all(convergence)
  list(ligne = ligne, ajustes = ajustes)
}

#' Document de comparaison des familles.
ecrire_document_familles <- function(tableau, proportion_moyenne, chemin = "docs/dlnm_alternative_families.md") {
  fmt <- function(x, d = 3) formatC(x, format = "f", digits = d, decimal.mark = ",")
  noms <- c(pm25 = "PM2.5", no2 = "NO2", o3 = "O3")
  # changement de proportion au taux moyen : dérivée du logit inverse, p (1 - p) × coefficient
  delta_points <- proportion_moyenne * (1 - proportion_moyenne) * tableau$coef_beta * DENOMINATEUR
  lignes <- c(
    "# Sensibilité à la famille de distribution : quasi-binomiale et bêta",
    "",
    paste("Document produit par `Rscript src/models/dlnm_alternative_families.R` (ticket PULMO-032).",
          "Ne pas modifier à la main."),
    "",
    sprintf("Département test : %s (Paris). Polluants : PM2.5, NO2 et O3.", DEPARTEMENT_TEST),
    "",
    "## Pourquoi d'autres familles",
    "",
    "Le taux d'asthme est un nombre de passages pour 100 000 passages aux urgences, donc une proportion",
    "bornée entre 0 et 100 000. Le modèle principal le traite comme une variable continue après passage au",
    "logarithme. Deux familles prennent en compte la nature de proportion : la quasi-binomiale et la bêta.",
    "",
    "## Équations",
    "",
    "Les trois modèles partagent les mêmes variables explicatives :",
    "`cb.polluant + cb.temperature + ns(humidite, 3) + ns(temps, ddl) + ira_lag0 + vacances + ferie`,",
    "où `cb.polluant` est la cross-basis du polluant (exposition linéaire, retards 0 à 4 semaines) et",
    "`cb.temperature` celle de la température.",
    "",
    "1. **Gaussien (modèle principal)** :",
    "   `log(taux + 1) = beta0 + X beta + erreur`, erreur de loi normale de variance constante ;",
    "   `glm(log(taux + 1) ~ cb.polluant + ..., family = gaussian())`.",
    "2. **Quasi-binomial** :",
    "   `logit(p) = beta0 + X beta`, avec p = taux / 100 000, variance = phi × p (1 - p) / n ;",
    "   `glm(cbind(taux, 100000 - taux) ~ cb.polluant + ..., family = quasibinomial())`.",
    "   Le paramètre de dispersion phi est estimé librement (surdispersion permise).",
    "3. **Bêta** :",
    "   `y = (taux + 0,01) / 100000,01`, y suit une loi bêta de moyenne mu et de précision phi,",
    "   `logit(mu) = beta0 + X beta`, variance = mu (1 - mu) / (1 + phi) ;",
    "   `betareg::betareg(y ~ cb.polluant + ..., link = \"logit\")`. Le décalage de 0,01 garantit une",
    "   proportion strictement comprise entre 0 et 1, comme l'exige la loi bêta.",
    "",
    "## Interprétation des coefficients",
    "",
    "Le coefficient comparé est l'effet cumulé sur 0 à 4 semaines pour +10 µg/m³, sur l'échelle du lien.",
    "",
    "- **Gaussien** : exp(coefficient) est un **multiplicateur de taux** (1,05 = taux plus élevé de 5 %).",
    "- **Quasi-binomial** : exp(coefficient) est un **rapport de cotes** (odds ratio) de passage pour asthme.",
    "  Comme la proportion est petite (environ 1,4 %), un rapport de cotes est très proche d'un multiplicateur",
    "  de taux.",
    "- **Bêta** : le coefficient agit sur le logit de la proportion moyenne ; il se lit comme un",
    "  **changement de proportion**, soit p (1 - p) × coefficient au niveau moyen, exprimé ici en passages",
    "  pour 100 000.",
    "",
    "## Résultats",
    "",
    paste("| Polluant | Gaussien | Quasi-binomial | Bêta | Écart quasi-binomial | Écart bêta |",
          "Changement bêta (pour 100 000) |"),
    "|---|---|---|---|---|---|---|",
    sprintf(
      "| %s | %s (×%s) | %s (×%s) | %s (×%s) | %s %% | %s %% | %s |",
      noms[tableau$polluant], fmt(tableau$coef_gaussien), fmt(exp(tableau$coef_gaussien)),
      fmt(tableau$coef_quasibinom), fmt(exp(tableau$coef_quasibinom)), fmt(tableau$coef_beta),
      fmt(exp(tableau$coef_beta)), fmt(tableau$ecart_quasibinom_pct, 1), fmt(tableau$ecart_beta_pct, 1),
      fmt(delta_points, 1)
    ),
    "",
    sprintf(
      "Proportion moyenne à Paris : %s %% ; dispersion quasi-binomiale : %s à %s ; précision bêta phi : %s à %s.",
      fmt(100 * proportion_moyenne, 2), fmt(min(tableau$dispersion_quasibinom), 1),
      fmt(max(tableau$dispersion_quasibinom), 1), fmt(min(tableau$phi_beta), 0), fmt(max(tableau$phi_beta), 0)
    ),
    sprintf(
      "Écart relatif maximal entre une famille alternative et le gaussien : %s %% (seuil de lecture : 20 %%).",
      fmt(max(tableau$ecart_relatif_pct), 1)
    ),
    "",
    if (max(tableau$ecart_relatif_pct) < 20) {
      "Les conclusions ne dépendent pas de la famille retenue : les trois modèles donnent des effets proches."
    } else {
      paste("Au moins un polluant change de plus de 20 % selon la famille : la conclusion sur ce polluant",
            "dépend du modèle et doit être présentée avec cette réserve.")
    },
    "",
    "Les trois familles partagent la même spline du temps : la confusion saisonnière mise en évidence par",
    "PULMO-031 (effets forts de PM2.5 et NO2, effet protecteur de l'ozone) se retrouve dans les trois ; ce",
    "ticket ne mesure que la sensibilité à la famille, pas à la structure du modèle.",
    "",
    "## Limites",
    "",
    "- **Gaussien** : simple et robuste, mais approximatif ; il ignore que le taux est une proportion et",
    "  suppose une variance constante sur l'échelle logarithmique.",
    "- **Quasi-binomial** : adapté à une proportion avec surdispersion, mais le dénominateur fixe de",
    "  100 000 est conventionnel (le vrai nombre de passages varie chaque semaine) et l'absence de",
    "  vraisemblance interdit l'AIC.",
    "- **Bêta** : plus précis pour une proportion continue, mais il exige une transformation plus",
    "  complexe (décalage pour éviter 0 et 1), il est plus lent et ses coefficients sont moins intuitifs.",
    "- **Un seul département** : la comparaison porte sur Paris ; elle n'est pas généralisée aux 8",
    "  départements.",
    "",
    "## Recommandation",
    "",
    "Garder le modèle **gaussien** pour le produit minimal viable : il est simple, rapide, et ses",
    "coefficients se lisent directement comme des multiplicateurs de taux. Utiliser les familles",
    "quasi-binomiale et bêta en **analyse de sensibilité**, pour vérifier que les conclusions ne dépendent",
    "pas de la famille retenue.",
    ""
  )
  con <- file(chemin, open = "wb")
  on.exit(close(con))
  writeLines(enc2utf8(lignes), con, sep = "\n", useBytes = TRUE)
  invisible(length(lignes))
}

main_familles <- function(chemin_config = "config/config.yaml") {
  debut <- Sys.time()
  cfg <- lire_config(chemin_config)
  donnees <- lire_departement(DEPARTEMENT_TEST)
  resultats <- lapply(names(POLLUANTS), function(nom) comparer_familles(donnees, nom, cfg))
  tableau <- do.call(rbind, lapply(resultats, `[[`, "ligne"))
  dir.create("models", showWarnings = FALSE)
  dir.create("docs", showWarnings = FALSE)
  utils::write.csv(tableau, "models/dlnm_alternative_families.csv", row.names = FALSE)
  proportion_moyenne <- mean(donnees$taux_asthme, na.rm = TRUE) / DENOMINATEUR
  n_lignes <- ecrire_document_familles(tableau, proportion_moyenne)
  message(sprintf(
    "9 modèles ajustés et convergés (département %s) ; écart relatif maximal %.1f %% ; document de %d lignes ; %.0f s",
    DEPARTEMENT_TEST, max(tableau$ecart_relatif_pct), n_lignes,
    as.numeric(difftime(Sys.time(), debut, units = "secs"))
  ))
  invisible(tableau)
}

if (sys.nframe() == 0) {
  main_familles()
}

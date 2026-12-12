# Multiplicateurs de taux pour une hausse de 10 µg/m³ : modèles DLNM à exposition linéaire (ticket PULMO-029).
#
# Utilisation, depuis la racine du projet : Rscript src/models/dlnm_rr.R
#
# Pour chaque département et chaque polluant, la cross-basis du polluant est construite avec
# argvar = list(fun = "lin") et l'arglag retenu en PULMO-026 ; le reste du modèle est celui de
# PULMO-027 (cross-basis de la température, humidité, spline du temps, infections respiratoires,
# vacances, jours fériés, pollen si moins de 10 % de valeurs manquantes). Avec une exposition
# linéaire, l'effet d'une hausse de 10 µg/m³ ne dépend plus du niveau de départ :
#   crosspred avec at = 10 et cen = 0
# donne l'effet par retard (matfit) et l'effet cumulé sur 0 à 4 semaines (allfit), dont
# l'exponentielle est le multiplicateur, avec leurs intervalles de confiance à 95 % tirés de la
# matrice de variance-covariance.
# Le modèle étant gaussien sur log(taux + 1), exp(effet) est un multiplicateur de taux, pas un
# risque relatif strict (qui supposerait un modèle de Poisson).
#
# Sorties : models/dlnm_rr_pm25.csv, models/dlnm_rr_no2.csv, models/dlnm_rr_o3.csv (une ligne par
# département) et docs/dlnm_rr_interpretation.md.

if (!exists("build_crossbasis", mode = "function")) {
  source(file.path("src", "models", "dlnm_crossbasis.R"))
}
if (!exists("ajuster_dlnm", mode = "function")) {
  source(file.path("src", "models", "dlnm_fit.R"))
}

HAUSSE_RR <- 10       # multiplicateur rapporté pour une hausse de 10 µg/m³
SEUIL_NON_LINEAIRE <- 10  # écart d'AIC (linéaire moins spline) au-delà duquel la relation est nettement non linéaire

#' Modèle de PULMO-027 avec une exposition linéaire pour le polluant.
ajuster_lineaire <- function(donnees, polluant, cfg, pollen = inclure_pollen(donnees)) {
  if (cfg$arglag_degree > cfg$lags_max) stop("arglag_degree ne peut pas dépasser lags_max")
  cb_polluant <- dlnm::crossbasis(
    donnees[[polluant]],
    lag = cfg$lags_max,
    argvar = list(fun = "lin"),
    arglag = list(fun = cfg$arglag_fun, degree = cfg$arglag_degree)
  )
  cb_temperature <- build_crossbasis(donnees$temperature_mean, cfg)
  df_temps <- max(1, round(cfg$time_df_per_year * nrow(donnees) / SEMAINES_PAR_AN))
  termes <- c(
    "cb_polluant", "cb_temperature", "splines::ns(humidity_mean, df = 3)",
    "splines::ns(time, df = df_temps)", "ira_lag0", "vacances", "ferie"
  )
  if (pollen) termes <- c(termes, "splines::ns(pollen_total, df = 3)")
  formule <- stats::as.formula(paste("log(taux_asthme + 1) ~", paste(termes, collapse = " + ")))
  modele <- stats::glm(formule, family = stats::gaussian(), data = donnees)
  list(modele = modele, cb_polluant = cb_polluant, pollen = pollen, polluant = polluant)
}

#' Multiplicateurs par retard et cumulés pour une hausse de 10 µg/m³, avec leurs IC à 95 %.
#'
#' Avec un lien identité (gaussien), crosspred ne remplit pas matRRfit ni allRRfit, qu'il réserve
#' aux liens log et logit : les multiplicateurs sont donc exp(matfit), exp(matlow), exp(mathigh),
#' et de même pour le cumul, ce qui revient au même calcul puisque la réponse est log(taux + 1).
multiplicateurs <- function(ajuste, lags_max) {
  cb_polluant <- ajuste$cb_polluant  # crosspred retrouve les coefficients par ce nom
  p <- dlnm::crosspred(cb_polluant, ajuste$modele, at = HAUSSE_RR, cen = 0)
  ligne <- list()
  for (retard in 0:lags_max) {
    colonne <- paste0("lag", retard)
    ligne[[paste0(colonne, "_rr")]] <- exp(unname(p$matfit[1, colonne]))
    ligne[[paste0(colonne, "_ci_lower")]] <- exp(unname(p$matlow[1, colonne]))
    ligne[[paste0(colonne, "_ci_upper")]] <- exp(unname(p$mathigh[1, colonne]))
  }
  ligne$cumul_rr <- exp(unname(p$allfit[1]))
  ligne$cumul_ci_lower <- exp(unname(p$alllow[1]))
  ligne$cumul_ci_upper <- exp(unname(p$allhigh[1]))
  ligne$cumul_log <- unname(p$allfit[1])
  ligne$cumul_se <- unname(p$allse[1])
  if (length(ligne) != 3 * (lags_max + 1) + 5) stop("crosspred n'a pas renvoyé tous les effets attendus")
  as.data.frame(ligne)
}

#' AIC du modèle spline de PULMO-027 : lu dans models/dlnm_fit_stats.csv, sinon réajusté.
aic_spline <- function(donnees, departement, nom, cfg, stats_fit = NULL) {
  if (!is.null(stats_fit)) {
    ligne <- stats_fit[as.character(stats_fit$dept) == departement & stats_fit$polluant == nom, ]
    if (nrow(ligne) == 1) return(ligne$AIC)
  }
  stats::AIC(ajuster_dlnm(donnees, POLLUANTS[[nom]], cfg)$modele)
}

#' Tableau d'un polluant : une ligne par département.
table_polluant <- function(departements, nom, cfg, donnees_par_dept, stats_fit = NULL) {
  lignes <- lapply(departements, function(departement) {
    donnees <- donnees_par_dept[[departement]]
    ajuste <- ajuster_lineaire(donnees, POLLUANTS[[nom]], cfg)
    if (!ajuste$modele$converged) stop("le modèle linéaire n'a pas convergé : ", departement, " ", nom)
    cbind(
      data.frame(dept = departement),
      multiplicateurs(ajuste, cfg$lags_max),
      data.frame(
        aic_lin = stats::AIC(ajuste$modele),
        aic_spline = aic_spline(donnees, departement, nom, cfg, stats_fit)
      )
    )
  })
  do.call(rbind, lignes)
}

#' Document de lecture des multiplicateurs de taux.
ecrire_interpretation <- function(tables, ecarts_types, chemin = "docs/dlnm_rr_interpretation.md") {
  fmt <- function(x, d = 3) formatC(x, format = "f", digits = d, decimal.mark = ",")
  noms <- c(pm25 = "PM2.5", no2 = "NO2", o3 = "O3")
  resume <- unlist(lapply(names(tables), function(nom) {
    t <- tables[[nom]]
    ecart <- t$aic_lin - t$aic_spline
    c(
      sprintf("### %s", noms[[nom]]),
      "",
      sprintf(
        "Écart type des moyennes hebdomadaires sur la région : %s µg/m³, soit %s écart(s) type(s) pour 10 µg/m³.",
        fmt(ecarts_types[[nom]], 1), fmt(HAUSSE_RR / ecarts_types[[nom]], 1)
      ),
      "",
      "| Département | Multiplicateur cumulé 0 à 4 semaines | IC 95 % | AIC linéaire | AIC spline | Écart |",
      "|---|---|---|---|---|---|",
      sprintf(
        "| %s | %s | %s à %s | %s | %s | %s%s |",
        t$dept, fmt(t$cumul_rr), fmt(t$cumul_ci_lower), fmt(t$cumul_ci_upper),
        fmt(t$aic_lin, 1), fmt(t$aic_spline, 1), fmt(ecart, 1),
        ifelse(ecart > SEUIL_NON_LINEAIRE, " (nettement non linéaire)", "")
      ),
      ""
    )
  }))
  non_lineaires <- sum(vapply(tables, function(t) sum(t$aic_lin - t$aic_spline > SEUIL_NON_LINEAIRE), numeric(1)))
  lignes <- c(
    "# Lire un multiplicateur de taux",
    "",
    "Document produit par `Rscript src/models/dlnm_rr.R` (ticket PULMO-029). Ne pas modifier à la main.",
    "",
    "## Ce que mesure le chiffre",
    "",
    "Les modèles de ce ticket reprennent ceux de PULMO-027, avec une seule différence : l'effet du polluant",
    "est supposé linéaire (`argvar = list(fun = \"lin\")`). L'effet d'une hausse de 10 µg/m³ est alors le",
    "même quel que soit le niveau de départ, ce qui permet de le résumer par un seul chiffre par département,",
    "comparable à la littérature. Il est calculé par `crosspred(cb, model, at = 10, cen = 0)`.",
    "",
    "Le modèle est gaussien sur le logarithme du taux, `log(taux_asthme + 1)`. L'exponentielle d'un effet est",
    "donc un **multiplicateur de taux** et non un risque relatif strict, qui supposerait un modèle de Poisson",
    "sur des comptages. Le `+ 1` est négligeable quand le taux est grand devant 1.",
    "",
    "**Exemple** : un multiplicateur de 1,05 signifie que le taux de passages aux urgences pour asthme est",
    "multiplié par 1,05, soit une hausse de 5 %, quand le polluant augmente de 10 µg/m³. Un multiplicateur",
    "de 0,97 signifie une baisse de 3 %. Un intervalle de confiance qui contient 1 signifie que l'effet n'est",
    "pas distinguable de zéro au seuil de 5 %.",
    "",
    "- **Par retard** (`lag0_rr` à `lag4_rr`) : effet d'une hausse survenue 0, 1, 2, 3 ou 4 semaines plus tôt.",
    "- **Cumulé** (`cumul_rr`) : effet d'une hausse maintenue pendant les semaines 0 à 4 ; c'est le produit",
    "  des multiplicateurs par retard. `cumul_log` et `cumul_se` donnent le même effet sur l'échelle",
    "  logarithmique, avec son erreur standard, pour la méta-analyse (`exp(cumul_log) = cumul_rr`).",
    "",
    "## Ce que le chiffre ne dit pas",
    "",
    "Ce chiffre résume une relation **supposée linéaire**. La forme réelle de la relation, estimée avec une",
    "spline, est donnée par les courbes d'exposition-réponse du ticket PULMO-028",
    "(`docs/figures/dlnm_overall_*.png`). Quand l'AIC du modèle linéaire dépasse de plus de 10 points celui",
    "du modèle spline, la relation est nettement non linéaire et le multiplicateur est un résumé grossier :",
    sprintf("%d modèle(s) sur %d sont dans ce cas.", non_lineaires, sum(vapply(tables, nrow, integer(1)))),
    "",
    "## Limites",
    "",
    "- **Dénominateur** : le taux rapporte les passages pour asthme à l'activité des urgences (passages toutes",
    "  causes), pas à la population. Un multiplicateur de taux n'est donc pas un risque individuel.",
    "- **Autocorrélation des résidus** : elle reste forte dans les modèles de PULMO-027 ; les erreurs",
    "  standard, et donc les intervalles de confiance, sont probablement trop étroits.",
    "- **Confusion saisonnière** : la pollution, la température et les épidémies virales suivent la même",
    "  saison ; une spline du temps à faible nombre de degrés de liberté peut laisser une part de cette",
    "  saisonnalité attribuée au polluant (sensibilité en PULMO-031).",
    "- **Taille de la hausse** : 10 µg/m³ représente plusieurs écarts types des moyennes hebdomadaires",
    "  (tableaux ci-dessous) ; c'est l'unité de la littérature, pas une variation habituelle d'une semaine à l'autre.",
    "- **Étude écologique** : les expositions sont des moyennes départementales hebdomadaires ; elles ne",
    "  mesurent pas l'exposition des personnes.",
    "- **Modèles monopolluants** : chaque polluant est estimé séparément ; leurs effets ne s'additionnent pas.",
    "",
    "## Multiplicateurs cumulés par département",
    "",
    resume
  )
  con <- file(chemin, open = "wb")
  on.exit(close(con))
  writeLines(enc2utf8(lignes), con, sep = "\n", useBytes = TRUE)
  invisible(non_lineaires)
}

main_rr <- function(chemin_config = "config/config.yaml") {
  debut <- Sys.time()
  cfg <- lire_config(chemin_config)
  texte <- readLines(chemin_config, encoding = "UTF-8", warn = FALSE)
  departements <- vapply(yaml::yaml.load(paste(texte, collapse = "\n"))$departements, as.character, character(1))
  donnees_par_dept <- stats::setNames(lapply(departements, lire_departement), departements)
  stats_fit <- if (file.exists("models/dlnm_fit_stats.csv")) utils::read.csv("models/dlnm_fit_stats.csv") else NULL
  dir.create("models", showWarnings = FALSE)
  dir.create("docs", showWarnings = FALSE)
  tables <- list()
  for (nom in names(POLLUANTS)) {
    tables[[nom]] <- table_polluant(departements, nom, cfg, donnees_par_dept, stats_fit)
    utils::write.csv(tables[[nom]], sprintf("models/dlnm_rr_%s.csv", nom), row.names = FALSE)
  }
  tous <- do.call(rbind, donnees_par_dept)
  ecarts_types <- vapply(POLLUANTS, function(colonne) stats::sd(tous[[colonne]], na.rm = TRUE), numeric(1))
  non_lineaires <- ecrire_interpretation(tables, ecarts_types)
  message(sprintf(
    "%d modèles linéaires ajustés ; %d nettement non linéaire(s) ; %.0f s",
    sum(vapply(tables, nrow, integer(1))), non_lineaires,
    as.numeric(difftime(Sys.time(), debut, units = "secs"))
  ))
  invisible(tables)
}

if (sys.nframe() == 0) {
  main_rr()
}

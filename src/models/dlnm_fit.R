# Ajustement des 24 modèles DLNM gaussiens : 8 départements × 3 polluants (ticket PULMO-027).
#
# Utilisation, depuis la racine du projet : Rscript src/models/dlnm_fit.R
#
# Pour chaque département, les cross-basis du polluant et de la température sont construites sur
# les données du département (build_crossbasis, PULMO-026, paramètres de config/config.yaml), puis :
#   glm(log(taux_asthme + 1) ~ cb_polluant + cb_temperature + ns(humidity_mean, df = 3)
#       + ns(time, df = time_df_per_year × nb_annees) + ira_lag0 + vacances + ferie
#       [+ ns(pollen_total, df = 3)], family = gaussian())
# Le pollen n'entre que si sa part de valeurs manquantes est inférieure à 10 % (règle de
# PULMO-077) ; periode_covid n'entre pas (colinéaire à la spline du temps, voir PULMO-031).
#
# Diagnostics des résidus : test de Ljung et Box (lag = 10), test de Shapiro et Wilk, PACF.
# Si la valeur p de Ljung et Box est inférieure ou égale à 0,01, le modèle est réajusté en
# sensibilité avec le résidu de la semaine précédente (terme autorégressif) et l'effet cumulé du
# polluant est comparé entre les deux ajustements.
#
# Sorties : models/dlnm_dept<code>_<polluant>.rds (24 fichiers), models/dlnm_fit_stats.csv,
# docs/figures/dlnm_pacf_residus.png et docs/dlnm_fit_diagnostics.md.

if (!exists("build_crossbasis", mode = "function")) {
  source(file.path("src", "models", "dlnm_crossbasis.R"))
}

SEUIL_POLLEN_MANQUANT <- 0.10
SEUIL_LJUNG_BOX <- 0.01
OBJECTIF_LJUNG_BOX <- 0.80
LAG_LJUNG_BOX <- 10
HAUSSE_EFFET <- 10  # effet cumulé rapporté pour une hausse de 10 µg/m³ au-dessus de cen

#' Le pollen entre-t-il dans le modèle (part manquante inférieure à 10 %) ?
inclure_pollen <- function(donnees) {
  mean(is.na(donnees$pollen_total)) < SEUIL_POLLEN_MANQUANT
}

#' Modèle DLNM d'un polluant sur un département.
ajuster_dlnm <- function(donnees, polluant, cfg, pollen = inclure_pollen(donnees), residu_ar = NULL) {
  cb_polluant <- build_crossbasis(donnees[[polluant]], cfg)
  cb_temperature <- build_crossbasis(donnees$temperature_mean, cfg)
  df_temps <- max(1, round(cfg$time_df_per_year * nrow(donnees) / SEMAINES_PAR_AN))
  termes <- c(
    "cb_polluant", "cb_temperature", "splines::ns(humidity_mean, df = 3)",
    "splines::ns(time, df = df_temps)", "ira_lag0", "vacances", "ferie"
  )
  if (pollen) termes <- c(termes, "splines::ns(pollen_total, df = 3)")
  if (!is.null(residu_ar)) {
    donnees$residu_ar <- residu_ar
    termes <- c(termes, "residu_ar")
  }
  formule <- stats::as.formula(paste("log(taux_asthme + 1) ~", paste(termes, collapse = " + ")))
  modele <- stats::glm(formule, family = stats::gaussian(), data = donnees)
  list(
    modele = modele, cb_polluant = cb_polluant, cb_temperature = cb_temperature,
    df_temps = df_temps, pollen = pollen, polluant = polluant
  )
}

#' Résidus alignés sur les lignes du département (NA pour les semaines écartées).
residus_alignes <- function(modele, donnees) {
  residus <- stats::residuals(modele)
  r <- rep(NA_real_, nrow(donnees))
  r[match(names(residus), rownames(donnees))] <- residus
  r
}

#' Tests de Ljung et Box et de Shapiro et Wilk sur les résidus.
diagnostiquer <- function(modele) {
  r <- stats::residuals(modele)
  list(
    ljung_box_p = stats::Box.test(r, lag = LAG_LJUNG_BOX, type = "Ljung-Box")$p.value,
    shapiro_p = stats::shapiro.test(r)$p.value
  )
}

#' Effet cumulé sur les retards 0 à lags_max d'une hausse de 10 µg/m³ au-dessus de cen, en %.
effet_cumule <- function(ajuste, cen) {
  cb_polluant <- ajuste$cb_polluant  # crosspred retrouve les coefficients par ce nom
  prediction <- dlnm::crosspred(cb_polluant, ajuste$modele, cen = cen, at = cen + HAUSSE_EFFET)
  100 * (exp(c(prediction$allfit, prediction$alllow, prediction$allhigh)) - 1)
}

#' Ajustement, diagnostics et sensibilité autorégressive d'un département et d'un polluant.
traiter <- function(donnees, departement, nom, cfg) {
  polluant <- POLLUANTS[[nom]]
  ajuste <- ajuster_dlnm(donnees, polluant, cfg)
  m <- ajuste$modele
  diag <- diagnostiquer(m)
  effet <- effet_cumule(ajuste, cfg$cen[[nom]])
  n_obs <- stats::nobs(m)
  n_params <- nombre_parametres(m)
  ligne <- data.frame(
    dept = departement, polluant = nom, n_obs = n_obs, n_params = n_params,
    obs_par_param = round(n_obs / n_params, 2), AIC = stats::AIC(m), BIC = stats::BIC(m),
    R2_ajuste = 1 - (m$deviance / m$df.residual) / (m$null.deviance / m$df.null),
    dispersion_param = summary(m)$dispersion, Ljung_Box_p = diag$ljung_box_p, Shapiro_p = diag$shapiro_p,
    converged = m$converged, pollen = ajuste$pollen, effet_cumule_pct = effet[1],
    effet_cumule_bas = effet[2], effet_cumule_haut = effet[3],
    Ljung_Box_p_ar = NA_real_, effet_cumule_pct_ar = NA_real_
  )
  if (diag$ljung_box_p <= SEUIL_LJUNG_BOX) {
    residu <- residus_alignes(m, donnees)
    ar <- ajuster_dlnm(donnees, polluant, cfg, pollen = ajuste$pollen, residu_ar = c(NA, utils::head(residu, -1)))
    ligne$Ljung_Box_p_ar <- diagnostiquer(ar$modele)$ljung_box_p
    ligne$effet_cumule_pct_ar <- effet_cumule(ar, cfg$cen[[nom]])[1]
  }
  ajuste$departement <- departement
  ajuste$cfg <- cfg[c("lags_max", "argvar_fun", "argvar_df", "arglag_fun", "arglag_degree", "time_df_per_year")]
  list(ligne = ligne, ajuste = ajuste)
}

#' Graphiques d'autocorrélation partielle des résidus des 24 modèles.
tracer_pacf <- function(resultats, fichier) {
  grDevices::png(fichier, width = 1500, height = 1700, res = 110)
  on.exit(grDevices::dev.off())
  ancien <- graphics::par(mfrow = c(8, 3), mar = c(2.2, 2.5, 1.8, 0.5), mgp = c(1.3, 0.4, 0), cex = 0.6)
  on.exit(graphics::par(ancien), add = TRUE, after = FALSE)
  for (r in resultats) {
    stats::pacf(
      stats::residuals(r$ajuste$modele), lag.max = 20,
      main = sprintf("%s %s (Ljung-Box p = %.3f)", r$ligne$dept, r$ligne$polluant, r$ligne$Ljung_Box_p)
    )
  }
  invisible(fichier)
}

#' Document de diagnostic : convergence, paramètres, Ljung et Box, Shapiro et Wilk, sensibilité.
ecrire_diagnostics <- function(stats_df, chemin = "docs/dlnm_fit_diagnostics.md") {
  fmt <- function(x, d = 3) ifelse(is.na(x), "", formatC(x, format = "f", digits = d, decimal.mark = ","))
  part <- mean(stats_df$Ljung_Box_p > SEUIL_LJUNG_BOX)
  ar <- stats_df[!is.na(stats_df$Ljung_Box_p_ar), ]
  lignes <- c(
    "# Diagnostics des 24 modèles DLNM",
    "",
    "Document produit par `Rscript src/models/dlnm_fit.R` (ticket PULMO-027). Ne pas modifier à la main.",
    "",
    sprintf(
      "- Modèles ajustés : %d ; convergés : %d ; paramètres : %d à %d ; observations par paramètre : %s à %s.",
      nrow(stats_df), sum(stats_df$converged), min(stats_df$n_params), max(stats_df$n_params),
      fmt(min(stats_df$obs_par_param), 1), fmt(max(stats_df$obs_par_param), 1)
    ),
    sprintf("- Pollen dans le modèle : %s (règle : part manquante inférieure à 10 %%, PULMO-077).",
            if (any(stats_df$pollen)) "oui" else "non"),
    sprintf(
      "- **Ljung et Box (lag = 10)** : %d modèles sur %d (%s) ont une valeur p supérieure à 0,01 ; objectif : 80 %%.",
      sum(stats_df$Ljung_Box_p > SEUIL_LJUNG_BOX), nrow(stats_df), paste0(fmt(100 * part, 0), " %")
    ),
    sprintf(
      "- **Shapiro et Wilk** : %d modèles sur %d ont une valeur p supérieure à 0,05.",
      sum(stats_df$Shapiro_p > 0.05), nrow(stats_df)
    ),
    "",
    "## Statistiques par modèle",
    "",
    paste0(
      "| Département | Polluant | n | Paramètres | AIC | R² ajusté | Ljung-Box p | Shapiro p | ",
      "Effet cumulé +10 µg/m³ (%) | IC 95 % | Ljung-Box p (AR) | Effet cumulé (AR) |"
    ),
    "|---|---|---|---|---|---|---|---|---|---|---|---|",
    sprintf(
      "| %s | %s | %d | %d | %s | %s | %s | %s | %s | %s à %s | %s | %s |",
      stats_df$dept, stats_df$polluant, as.integer(stats_df$n_obs), as.integer(stats_df$n_params),
      fmt(stats_df$AIC, 1), fmt(stats_df$R2_ajuste, 2), fmt(stats_df$Ljung_Box_p), fmt(stats_df$Shapiro_p),
      fmt(stats_df$effet_cumule_pct, 2), fmt(stats_df$effet_cumule_bas, 2), fmt(stats_df$effet_cumule_haut, 2),
      fmt(stats_df$Ljung_Box_p_ar), fmt(stats_df$effet_cumule_pct_ar, 2)
    ),
    "",
    "## Lecture",
    "",
    if (part >= OBJECTIF_LJUNG_BOX) {
      "L'objectif est atteint : l'autocorrélation résiduelle est faible pour la grande majorité des modèles."
    } else {
      paste(
        "L'objectif n'est pas atteint. Le taux d'asthme hebdomadaire est fortement autocorrélé (0,80 au retard 1,",
        "et encore 0,38 après retrait de la saison, PULMO-021) : les épidémies virales durent plusieurs semaines,",
        "ce que ni la spline du temps à 3 degrés de liberté par an ni l'incidence régionale des infections",
        "respiratoires ne captent entièrement. Les erreurs standard du modèle principal sont donc probablement",
        "sous-estimées."
      )
    },
    "",
    if (nrow(ar) > 0) {
      c(
        sprintf(
          paste(
            "**Sensibilité autorégressive** (%d modèles, résidu de la semaine précédente ajouté) : valeur p de",
            "Ljung et Box médiane %s avant, %s après ; écart absolu médian de l'effet cumulé : %s point(s) de",
            "pourcentage. Les effets de la pollution doivent être lus avec cette sensibilité (PULMO-031)."
          ),
          nrow(ar), fmt(stats::median(ar$Ljung_Box_p)), fmt(stats::median(ar$Ljung_Box_p_ar)),
          fmt(stats::median(abs(ar$effet_cumule_pct_ar - ar$effet_cumule_pct)), 2)
        )
      )
    } else {
      "Aucun modèle n'a eu besoin de la sensibilité autorégressive."
    },
    "",
    "L'effet cumulé est la variation du taux d'asthme, sommée sur les retards de 0 à 4 semaines, pour une",
    "hausse de 10 µg/m³ au-dessus du niveau de référence `cen` de `config/config.yaml`. C'est un indicateur",
    "de contrôle ; l'interprétation des effets relève de PULMO-028 et de la méta-analyse.",
    "",
    "![PACF des résidus](figures/dlnm_pacf_residus.png)",
    ""
  )
  con <- file(chemin, open = "wb")
  on.exit(close(con))
  writeLines(enc2utf8(lignes), con, sep = "\n", useBytes = TRUE)
  invisible(part)
}

main_fit <- function(chemin_config = "config/config.yaml") {
  debut <- Sys.time()
  cfg <- lire_config(chemin_config)
  departements <- vapply(
    yaml::yaml.load(paste(readLines(chemin_config, encoding = "UTF-8", warn = FALSE), collapse = "\n"))$departements,
    as.character, character(1)
  )
  dir.create("models", showWarnings = FALSE)
  resultats <- list()
  for (departement in departements) {
    donnees <- lire_departement(departement)
    for (nom in names(POLLUANTS)) {
      r <- traiter(donnees, departement, nom, cfg)
      fichier <- sprintf("models/dlnm_dept%s_%s.rds", departement, nom)
      saveRDS(r$ajuste, fichier, compress = "xz")
      resultats[[length(resultats) + 1]] <- r
    }
  }
  stats_df <- do.call(rbind, lapply(resultats, `[[`, "ligne"))
  if (!all(stats_df$converged)) stop("au moins un modèle n'a pas convergé")
  utils::write.csv(stats_df, "models/dlnm_fit_stats.csv", row.names = FALSE)
  dir.create("docs/figures", showWarnings = FALSE, recursive = TRUE)
  tracer_pacf(resultats, "docs/figures/dlnm_pacf_residus.png")
  part <- ecrire_diagnostics(stats_df)
  message(sprintf(
    "%d modèles ajustés et convergés ; Ljung-Box p > 0,01 : %.0f %% ; %d sensibilité(s) autorégressive(s) ; %.0f s",
    nrow(stats_df), 100 * part, sum(!is.na(stats_df$Ljung_Box_p_ar)),
    as.numeric(difftime(Sys.time(), debut, units = "secs"))
  ))
  invisible(stats_df)
}

if (sys.nframe() == 0) {
  main_fit()
}

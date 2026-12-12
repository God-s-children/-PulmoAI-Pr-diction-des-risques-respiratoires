# Analyses de sensibilité des modèles DLNM (ticket PULMO-031).
#
# Utilisation, depuis la racine du projet : Rscript src/models/dlnm_sensitivity.R
#
# Deux quantités sont comparées au modèle principal, pour les 24 combinaisons département × polluant :
#   - coef_* : effet cumulé sur 0 à 4 semaines pour +10 µg/m³ des modèles à exposition linéaire
#     (échelle logarithmique, comme cumul_log de PULMO-029), pour les variantes
#     sans_covid (semaines periode_covid exclues de l'ajustement), avec_covid (indicateur ajouté),
#     time2, time4, time5, time6 (degrés de liberté par an de la spline du temps), lag2, lag3
#     (retard maximal, degré de retard borné par le retard), arglag1 et arglag2 (degré du
#     polynôme de retard ; la température garde sa structure principale), pollen (ajouté s'il
#     est absent du modèle principal, retiré sinon),
#     multipolluant (PM2.5, NO2 et O3 ensemble, décision PULMO-023) et ar1 (résidu de la semaine
#     précédente du modèle principal en covariable) ;
#   - eff_p75_* : multiplicateur cumulé des modèles splines au 75e centile régional du polluant
#     par rapport au niveau de référence de PULMO-028, pour 2, 3 et 4 degrés de liberté.
# Écart relatif d'une variante : (variante - principal) / |principal| × 100, sur l'échelle
# logarithmique.
#
# Sorties : models/dlnm_sensitivity.csv, docs/figures/sensibilite_dispersion.png,
# docs/figures/sensibilite_spline_temps.png et docs/dlnm_sensitivity_report.md.

if (!exists("build_crossbasis", mode = "function")) {
  source(file.path("src", "models", "dlnm_crossbasis.R"))
}
if (!exists("ajuster_dlnm", mode = "function")) {
  source(file.path("src", "models", "dlnm_fit.R"))
}
if (!exists("lire_tous_departements", mode = "function")) {
  source(file.path("src", "models", "dlnm_predict.R"))
}

HAUSSE_SENS <- 10
SEUIL_ROBUSTE <- 20           # écart relatif moyen, en %, en dessous duquel l'effet est jugé robuste
MIN_SEMAINES_POLLEN <- 100    # semaines avec pollen nécessaires pour la variante pollen
CENTILE_P75 <- 0.75
VARIANTES_SPLINE <- c(df2 = 2, df3 = 3, df4 = 4)

#' Spécifications des variantes à exposition linéaire (la principale en premier).
variantes_lineaires <- function(cfg) {
  base <- list(lags_max = cfg$lags_max, arglag_degree = cfg$arglag_degree, time_df = cfg$time_df_per_year,
               covid = "non", pollen = NA, ar = FALSE, multi = FALSE)
  modifier <- function(...) utils::modifyList(base, list(...))
  list(
    principal = base,
    sans_covid = modifier(covid = "exclu"),
    avec_covid = modifier(covid = "indicateur"),
    time2 = modifier(time_df = 2),
    time4 = modifier(time_df = 4),
    time5 = modifier(time_df = 5),
    time6 = modifier(time_df = 6),
    lag2 = modifier(lags_max = 2, arglag_degree = min(cfg$arglag_degree, 2)),
    lag3 = modifier(lags_max = 3, arglag_degree = min(cfg$arglag_degree, 3)),
    arglag1 = modifier(arglag_degree = min(1, cfg$lags_max)),
    arglag2 = modifier(arglag_degree = min(2, cfg$lags_max)),
    pollen = modifier(pollen = TRUE),
    multipolluant = modifier(multi = TRUE),
    ar1 = modifier(ar = TRUE)
  )
}

#' Cross-basis linéaire d'un polluant pour une spécification.
base_lineaire <- function(x, spec, cfg) {
  if (spec$arglag_degree > spec$lags_max) stop("degré de retard supérieur au retard maximal")
  dlnm::crossbasis(x, lag = spec$lags_max, argvar = list(fun = "lin"),
                   arglag = list(fun = cfg$arglag_fun, degree = spec$arglag_degree))
}

#' Ajustement d'une variante linéaire. Renvoie NULL si la variante est sans objet (pollen absent).
ajuster_variante <- function(donnees, noms, spec, cfg, residu_ar = NULL) {
  env <- new.env(parent = globalenv())
  for (nom in noms) assign(paste0("cb_", nom), base_lineaire(donnees[[POLLUANTS[[nom]]]], spec, cfg), envir = env)
  # la température garde la structure principale : seules les bases des polluants changent
  assign("cb_temperature", build_crossbasis(donnees$temperature_mean, cfg), envir = env)
  pollen_principal <- inclure_pollen(donnees)
  avec_pollen <- if (isTRUE(spec$pollen)) !pollen_principal else pollen_principal
  # semaines de la période ajustée, pour la spline du temps (toutes les semaines, comme PULMO-027,
  # sauf quand la variante restreint la période)
  n_periode <- nrow(donnees)
  if (spec$covid == "exclu") {
    donnees$taux_asthme[donnees$periode_covid] <- NA
    n_periode <- sum(!donnees$periode_covid)
  }
  if (isTRUE(spec$pollen) && !pollen_principal) {
    if (sum(!is.na(donnees$pollen_total)) < MIN_SEMAINES_POLLEN) return(NULL)
    donnees$taux_asthme[is.na(donnees$pollen_total)] <- NA
    n_periode <- sum(!is.na(donnees$pollen_total))
  }
  assign("df_temps", max(1, round(spec$time_df * n_periode / SEMAINES_PAR_AN)), envir = env)
  termes <- c(paste0("cb_", noms), "cb_temperature", "splines::ns(humidity_mean, df = 3)",
              "splines::ns(time, df = df_temps)", "ira_lag0", "vacances", "ferie")
  if (spec$covid == "indicateur") termes <- c(termes, "periode_covid")
  if (avec_pollen) termes <- c(termes, "splines::ns(pollen_total, df = 3)")
  if (!is.null(residu_ar)) {
    donnees$residu_ar <- residu_ar
    termes <- c(termes, "residu_ar")
  }
  formule <- stats::as.formula(paste("log(taux_asthme + 1) ~", paste(termes, collapse = " + ")), env = env)
  modele <- stats::glm(formule, family = stats::gaussian(), data = donnees)
  list(modele = modele, bases = mget(paste0("cb_", noms), envir = env))
}

#' Effet cumulé linéaire pour +10 µg/m³ (échelle logarithmique) et son erreur standard.
effet_lineaire <- function(modele, base, prefixe) {
  coefs <- stats::coef(modele)
  indices <- grep(paste0("^", prefixe, "v"), names(coefs))
  if (length(indices) == 0 || anyNA(coefs[indices])) stop("coefficients absents ou non estimables : ", prefixe)
  p <- dlnm::crosspred(base, coef = coefs[indices], vcov = stats::vcov(modele)[indices, indices, drop = FALSE],
                       model.link = "log", at = HAUSSE_SENS, cen = 0)
  c(coef = unname(p$allfit[1]), se = unname(p$allse[1]))
}

#' Ljung et Box (lag 10) sur les résidus d'un modèle.
ljung_box <- function(modele) {
  stats::Box.test(stats::residuals(modele), lag = LAG_LJUNG_BOX, type = "Ljung-Box")$p.value
}

#' Multiplicateur cumulé d'un modèle spline au 75e centile régional, par rapport à cen.
effet_p75 <- function(donnees, nom, cfg, argvar_df, p75) {
  cfg_df <- utils::modifyList(cfg, list(argvar_df = argvar_df))
  ajuste <- ajuster_dlnm(donnees, POLLUANTS[[nom]], cfg_df)
  if (!ajuste$modele$converged) stop("modèle spline non convergé : ", nom, " df ", argvar_df)
  cb_polluant <- ajuste$cb_polluant  # crosspred retrouve les coefficients par ce nom
  p <- dlnm::crosspred(cb_polluant, ajuste$modele, cen = cfg$cen[[nom]], at = p75)
  exp(unname(p$allfit[1]))
}

#' Toutes les variantes d'un département : une ligne par polluant.
sensibilite_departement <- function(donnees, departement, cfg, p75) {
  specs <- variantes_lineaires(cfg)
  # état partagé par les fonctions locales : un environnement, modifié en place
  etat <- new.env()
  etat$lignes <- lapply(names(POLLUANTS), function(nom) data.frame(dept = departement, polluant = nom))
  names(etat$lignes) <- names(POLLUANTS)
  etat$n_modeles <- 0
  ajouter <- function(nom, colonne, valeur) etat$lignes[[nom]][[colonne]] <- valeur
  verifier <- function(ajuste) {
    if (!ajuste$modele$converged) stop("modèle non convergé, département ", departement)
    etat$n_modeles <- etat$n_modeles + 1
  }
  # modèle multipolluant : un seul ajustement pour les trois polluants
  multi <- ajuster_variante(donnees, names(POLLUANTS), specs$multipolluant, cfg)
  verifier(multi)
  for (nom in names(POLLUANTS)) {
    principal <- ajuster_variante(donnees, nom, specs$principal, cfg)
    verifier(principal)
    effet <- effet_lineaire(principal$modele, principal$bases[[1]], paste0("cb_", nom))
    ajouter(nom, "coef_principal", effet[["coef"]])
    ajouter(nom, "se_principal", effet[["se"]])
    for (variante in setdiff(names(specs), c("principal", "multipolluant", "ar1"))) {
      ajuste <- ajuster_variante(donnees, nom, specs[[variante]], cfg)
      if (is.null(ajuste)) {
        effet <- c(coef = NA_real_, se = NA_real_)
      } else {
        verifier(ajuste)
        effet <- effet_lineaire(ajuste$modele, ajuste$bases[[1]], paste0("cb_", nom))
      }
      ajouter(nom, paste0("coef_", variante), effet[["coef"]])
      ajouter(nom, paste0("se_", variante), effet[["se"]])
    }
    effet <- effet_lineaire(multi$modele, multi$bases[[paste0("cb_", nom)]], paste0("cb_", nom))
    ajouter(nom, "coef_multipolluant", effet[["coef"]])
    ajouter(nom, "se_multipolluant", effet[["se"]])
    residu <- residus_alignes(principal$modele, donnees)
    ar <- ajuster_variante(donnees, nom, specs$ar1, cfg, residu_ar = c(NA, utils::head(residu, -1)))
    verifier(ar)
    effet <- effet_lineaire(ar$modele, ar$bases[[1]], paste0("cb_", nom))
    ajouter(nom, "coef_ar1", effet[["coef"]])
    ajouter(nom, "se_ar1", effet[["se"]])
    ajouter(nom, "lb_p_principal", ljung_box(principal$modele))
    ajouter(nom, "lb_p_ar1", ljung_box(ar$modele))
    ajouter(nom, "eff_p75_principal", effet_p75(donnees, nom, cfg, cfg$argvar_df, p75[[nom]]))
    for (variante in names(VARIANTES_SPLINE)) {
      ajouter(nom, paste0("eff_p75_", variante), effet_p75(donnees, nom, cfg, VARIANTES_SPLINE[[variante]], p75[[nom]]))
    }
    etat$n_modeles <- etat$n_modeles + 1 + length(VARIANTES_SPLINE)
  }
  resultat <- do.call(rbind, etat$lignes)
  attr(resultat, "n_modeles") <- etat$n_modeles
  resultat
}

#' Noms des variantes linéaires comparées au principal (colonnes coef_*).
noms_variantes <- function(tableau) {
  setdiff(sub("^coef_", "", grep("^coef_", names(tableau), value = TRUE)), "principal")
}

#' Écarts relatifs, en %, sur l'échelle logarithmique.
ecarts_relatifs <- function(tableau) {
  for (v in noms_variantes(tableau)) {
    tableau[[paste0("ecart_", v)]] <- 100 * (tableau[[paste0("coef_", v)]] - tableau$coef_principal) /
      abs(tableau$coef_principal)
  }
  log_principal <- log(tableau$eff_p75_principal)
  for (v in names(VARIANTES_SPLINE)) {
    tableau[[paste0("ecart_p75_", v)]] <- 100 * (log(tableau[[paste0("eff_p75_", v)]]) - log_principal) /
      abs(log_principal)
  }
  tableau
}

#' Synthèse par variante : écart relatif absolu moyen et médian, part des modèles sous 20 %.
synthese_variantes <- function(tableau) {
  colonnes <- grep("^ecart_", names(tableau), value = TRUE)
  do.call(rbind, lapply(colonnes, function(colonne) {
    x <- abs(tableau[[colonne]])
    x <- x[is.finite(x)]
    data.frame(
      variante = sub("^ecart_", "", colonne), n = length(x),
      ecart_moyen = if (length(x)) mean(x) else NA_real_,
      ecart_median = if (length(x)) stats::median(x) else NA_real_,
      part_sous_seuil = if (length(x)) 100 * mean(x < SEUIL_ROBUSTE) else NA_real_
    )
  }))
}

#' Graphiques de dispersion : multiplicateur principal contre multiplicateur de chaque variante.
tracer_dispersion <- function(tableau, fichier) {
  variantes <- c(noms_variantes(tableau), paste0("p75_", names(VARIANTES_SPLINE)))
  couleurs <- c(pm25 = "firebrick", no2 = "darkorange", o3 = "steelblue")
  # une case par variante plus une pour la légende, sur une seule page (une deuxième page écraserait
  # la première dans le fichier PNG)
  colonnes <- 4
  lignes <- ceiling((length(variantes) + 1) / colonnes)
  grDevices::png(fichier, width = 1600, height = 400 * lignes, res = 110)
  on.exit(grDevices::dev.off())
  ancien <- graphics::par(mfrow = c(lignes, colonnes), mar = c(3.5, 3.5, 2, 0.5), mgp = c(2, 0.6, 0), cex = 0.7)
  on.exit(graphics::par(ancien), add = TRUE, after = FALSE)
  for (v in variantes) {
    if (startsWith(v, "p75_")) {
      x <- tableau$eff_p75_principal
      y <- tableau[[paste0("eff_p75_", sub("^p75_", "", v))]]
      axe <- "multiplicateur au 75e centile"
    } else {
      x <- exp(tableau$coef_principal)
      y <- exp(tableau[[paste0("coef_", v)]])
      axe <- "multiplicateur pour +10 µg/m³"
    }
    limites <- range(c(x, y), na.rm = TRUE)
    graphics::plot(x, y, col = couleurs[tableau$polluant], pch = 19, xlim = limites, ylim = limites,
                   xlab = paste("principal :", axe), ylab = "variante", main = v)
    graphics::abline(0, 1, lty = 2)
    graphics::abline(h = 1, v = 1, col = "grey70", lty = 3)
  }
  graphics::plot.new()
  graphics::legend("center", c("PM2.5", "NO2", "O3", "identité"), col = c(couleurs, "black"),
                   pch = c(19, 19, 19, NA), lty = c(NA, NA, NA, 2), bty = "n", cex = 1.2)
  invisible(fichier)
}

#' Multiplicateur médian (et étendue) selon les degrés de liberté par an de la spline du temps.
tableau_spline_temps <- function(tableau, cfg) {
  colonnes <- c(time2 = 2, principal = cfg$time_df_per_year, time4 = 4, time5 = 5, time6 = 6)
  colonnes <- colonnes[order(colonnes)]
  do.call(rbind, lapply(names(POLLUANTS), function(nom) {
    t <- tableau[tableau$polluant == nom, ]
    do.call(rbind, lapply(names(colonnes), function(v) {
      m <- exp(t[[paste0("coef_", v)]])
      data.frame(polluant = nom, ddl = colonnes[[v]], mediane = stats::median(m), min = min(m), max = max(m))
    }))
  }))
}

#' Courbes de sensibilité à la spline du temps.
tracer_spline_temps <- function(st, fichier) {
  couleurs <- c(pm25 = "firebrick", no2 = "darkorange", o3 = "steelblue")
  grDevices::png(fichier, width = 900, height = 600, res = 110)
  on.exit(grDevices::dev.off())
  graphics::plot(st$ddl, st$mediane, type = "n", ylim = range(c(st$min, st$max, 1)),
                 xlab = "degrés de liberté par an de la spline du temps",
                 ylab = "multiplicateur pour +10 µg/m³ (médiane et étendue des 8 départements)",
                 main = "Sensibilité des effets à la spline du temps")
  graphics::abline(h = 1, lty = 2)
  for (nom in names(couleurs)) {
    s <- st[st$polluant == nom, ]
    decalage <- c(pm25 = -0.08, no2 = 0, o3 = 0.08)[[nom]]
    graphics::segments(s$ddl + decalage, s$min, s$ddl + decalage, s$max, col = couleurs[[nom]])
    graphics::lines(s$ddl + decalage, s$mediane, col = couleurs[[nom]], lwd = 2, type = "b", pch = 19)
  }
  graphics::legend("topright", NOMS_AFFICHES, col = couleurs, lwd = 2, pch = 19, bty = "n")
  invisible(fichier)
}

#' Rapport de sensibilité.
ecrire_rapport_sens <- function(tableau, synthese, st, cfg, chemin = "docs/dlnm_sensitivity_report.md") {
  fmt <- function(x, d = 3) ifelse(is.na(x), "", formatC(x, format = "f", digits = d, decimal.mark = ","))
  mediane_mult <- function(colonne, nom) {
    stats::median(exp(tableau[[colonne]][tableau$polluant == nom]), na.rm = TRUE)
  }
  confusion <- vapply(names(POLLUANTS), function(nom) {
    s <- st[st$polluant == nom, ]
    sprintf(
      paste("- **%s** : multiplicateur médian %s avec 2 degrés de liberté par an, %s avec le choix principal (%s),",
            "%s avec 6 ; %s dans le modèle multipolluant ; %s avec le terme autorégressif."),
      NOMS_AFFICHES[[nom]], fmt(s$mediane[s$ddl == 2]), fmt(s$mediane[s$ddl == cfg$time_df_per_year]),
      cfg$time_df_per_year, fmt(s$mediane[s$ddl == 6]), fmt(mediane_mult("coef_multipolluant", nom)),
      fmt(mediane_mult("coef_ar1", nom))
    )
  }, character(1))
  robuste <- ifelse(is.na(synthese$ecart_moyen), "sans objet",
                    ifelse(synthese$ecart_moyen < SEUIL_ROBUSTE, "robuste", "non robuste"))
  identiques <- c(
    if (cfg$arglag_degree == 1) "`arglag1` (degré de retard 1)",
    if (cfg$arglag_degree == 2) "`arglag2` (degré de retard 2)",
    if (cfg$argvar_df %in% VARIANTES_SPLINE) sprintf("`p75_df%d`", cfg$argvar_df)
  )
  lignes <- c(
    "# Analyses de sensibilité des modèles DLNM",
    "",
    "Document produit par `Rscript src/models/dlnm_sensitivity.R` (ticket PULMO-031). Ne pas modifier à la main.",
    "",
    "## Méthode",
    "",
    sprintf(
      paste("Modèle principal : exposition linéaire, retard maximal %d semaines, polynôme de retard de degré %d,",
            "spline du temps à %s degrés de liberté par an, sans indicateur Covid, pollen %s",
            "(PULMO-027 et PULMO-029)."),
      cfg$lags_max, cfg$arglag_degree, cfg$time_df_per_year,
      if (any(!is.na(tableau$coef_pollen))) "selon la règle des 10 % de valeurs manquantes" else "absent"
    ),
    "Chaque variante change un seul choix. L'effet comparé est l'effet cumulé sur 0 à 4 semaines pour",
    "+10 µg/m³ sur l'échelle logarithmique ; pour la forme de l'exposition (`p75_df*`), c'est le multiplicateur",
    "des modèles splines au 75e centile régional par rapport au niveau de référence de PULMO-028.",
    "",
    if (length(identiques) > 0) {
      paste0("Les variantes ", paste(identiques, collapse = " et "), " coïncident avec le modèle principal",
             " (valeurs retenues en PULMO-026) : leur écart est nul par construction ;",
             " l'autre valeur sert de comparaison.")
    },
    "",
    "## Robustesse par variante",
    "",
    sprintf("Une variante est jugée robuste quand l'écart relatif absolu moyen est inférieur à %d %%.", SEUIL_ROBUSTE),
    "",
    "| Variante | Modèles | Écart moyen | Écart médian | Part sous 20 % | Lecture |",
    "|---|---|---|---|---|---|",
    sprintf("| %s | %d | %s %% | %s %% | %s %% | %s |", synthese$variante, as.integer(synthese$n),
            fmt(synthese$ecart_moyen, 1), fmt(synthese$ecart_median, 1), fmt(synthese$part_sous_seuil, 0), robuste),
    "",
    "Un écart relatif est instable quand l'effet principal est proche de zéro : une petite variation absolue",
    "donne alors un grand écart relatif. Dans ce cas, il faut comparer aussi les intervalles de confiance",
    "(colonnes `se_*` du fichier `models/dlnm_sensitivity.csv`) : deux intervalles qui se recouvrent largement",
    "indiquent des estimations compatibles malgré un écart relatif élevé.",
    "",
    "![Comparaison du modèle principal et des variantes](figures/sensibilite_dispersion.png)",
    "",
    "## Confusion saisonnière",
    "",
    "Les modèles principaux donnent des effets très forts pour PM2.5 et NO2 et un effet protecteur de l'ozone",
    "(PULMO-029 et PULMO-030), ce qui évoque une confusion par la saison. Trois tests la mesurent :",
    "",
    confusion,
    "",
    sprintf(
      "Autocorrélation des résidus : valeur p médiane de Ljung et Box %s sans terme autorégressif, %s avec.",
      fmt(stats::median(tableau$lb_p_principal)), fmt(stats::median(tableau$lb_p_ar1))
    ),
    "",
    paste("Lecture : si les multiplicateurs se rapprochent de 1 quand la spline du temps s'assouplit, une part de",
          "l'effet des modèles principaux venait de la saison et non du polluant. Une spline très souple peut aussi",
          "absorber une partie de l'effet réel : aucune valeur n'est vraie par construction, c'est la stabilité qui",
          "compte."),
    "",
    "![Sensibilité à la spline du temps](figures/sensibilite_spline_temps.png)",
    "",
    "## Variantes sans objet",
    "",
    sprintf("- Variante pollen : %d combinaison(s) sur %d sans estimation (moins de %d semaines avec pollen).",
            sum(is.na(tableau$coef_pollen)), nrow(tableau), MIN_SEMAINES_POLLEN),
    ""
  )
  con <- file(chemin, open = "wb")
  on.exit(close(con))
  writeLines(enc2utf8(lignes), con, sep = "\n", useBytes = TRUE)
  invisible(chemin)
}

main_sensitivity <- function(chemin_config = "config/config.yaml") {
  debut <- Sys.time()
  cfg <- lire_config(chemin_config)
  texte <- readLines(chemin_config, encoding = "UTF-8", warn = FALSE)
  departements <- vapply(yaml::yaml.load(paste(texte, collapse = "\n"))$departements, as.character, character(1))
  tous <- lire_tous_departements(departements)
  p75 <- vapply(POLLUANTS, function(colonne) unname(stats::quantile(tous[[colonne]], CENTILE_P75, na.rm = TRUE)),
                numeric(1))
  morceaux <- lapply(departements, function(d) sensibilite_departement(lire_departement(d), d, cfg, p75))
  n_modeles <- sum(vapply(morceaux, attr, numeric(1), "n_modeles"))
  tableau <- ecarts_relatifs(do.call(rbind, morceaux))
  rownames(tableau) <- NULL
  dir.create("models", showWarnings = FALSE)
  dir.create("docs/figures", showWarnings = FALSE, recursive = TRUE)
  utils::write.csv(tableau, "models/dlnm_sensitivity.csv", row.names = FALSE)
  synthese <- synthese_variantes(tableau)
  st <- tableau_spline_temps(tableau, cfg)
  tracer_dispersion(tableau, "docs/figures/sensibilite_dispersion.png")
  tracer_spline_temps(st, "docs/figures/sensibilite_spline_temps.png")
  ecrire_rapport_sens(tableau, synthese, st, cfg)
  message(sprintf("%d modèles ajustés et convergés ; %d lignes ; %.0f s", n_modeles, nrow(tableau),
                  as.numeric(difftime(Sys.time(), debut, units = "secs"))))
  attr(tableau, "n_modeles") <- n_modeles
  invisible(tableau)
}

if (sys.nframe() == 0) {
  main_sensitivity()
}

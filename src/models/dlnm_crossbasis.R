# Construction des cross-basis du DLNM et choix du paramétrage sur Paris (ticket PULMO-026).
#
# Utilisation, depuis la racine du projet : Rscript src/models/dlnm_crossbasis.R
#
# 1. build_crossbasis(x, cfg) construit la cross-basis d'une série d'exposition : spline naturelle
#    sur le niveau (argvar_df degrés de liberté), polynôme sur les retards de 0 à lags_max semaines
#    (arglag_degree). Elle est appelée pour chaque département (PULMO-027), car une cross-basis
#    dépend des données du département.
# 2. Sur le département 75, le modèle complet de PULMO-027 est ajusté pour les 18 combinaisons
#    argvar_df (2, 3, 4) × arglag_degree (1, 2) × time_df_per_year (2, 3, 4) et pour chacun des
#    polluants PM2.5, NO2 et O3 (54 modèles) ; la température utilise la même combinaison.
# 3. Règle de choix : parmi les combinaisons d'au plus 60 paramètres et d'au moins 6 observations
#    par paramètre, celle qui minimise la somme des AIC des trois polluants, ou la plus simple
#    (moins de paramètres) à moins de 2 points d'AIC de ce minimum.
#
# Sorties : models/crossbasis_aic.csv, models/crossbasis_75_{pm25,no2,o3,temperature}.rds,
# docs/figures/crossbasis_*.png, docs/dlnm_crossbasis_params.md et les trois paramètres
# retenus dans config/config.yaml (section dlnm).

GRILLE_ARGVAR_DF <- c(2, 3, 4)
GRILLE_ARGLAG_DEGREE <- c(1, 2)
GRILLE_TIME_DF <- c(2, 3, 4)
POLLUANTS <- c(pm25 = "pm25_mean", no2 = "no2_mean", o3 = "o3_mean")
SEMAINES_PAR_AN <- 52.18
PARAMETRES_MAX <- 60
OBSERVATIONS_PAR_PARAMETRE_MIN <- 6
TOLERANCE_AIC <- 2

#' Paramètres du DLNM lus dans config/config.yaml.
lire_config <- function(chemin = "config/config.yaml") {
  # lecture sans conversion d'encodage : fonctionne aussi dans une session R en locale C
  texte <- readLines(chemin, encoding = "UTF-8", warn = FALSE)
  cfg <- yaml::yaml.load(paste(texte, collapse = "\n"))$dlnm
  noms <- c("lags_max", "argvar_fun", "argvar_df", "arglag_fun", "arglag_degree", "time_df_per_year")
  manquants <- setdiff(noms, names(cfg))
  if (length(manquants) > 0) stop("paramètres DLNM absents de la configuration : ", toString(manquants))
  cfg
}

#' Cross-basis d'une série d'exposition hebdomadaire ordonnée dans le temps.
build_crossbasis <- function(x, cfg) {
  if (!is.numeric(x)) stop("la série d'exposition doit être numérique")
  if (cfg$arglag_degree > cfg$lags_max) {
    stop(sprintf(
      "arglag_degree (%d) ne peut pas dépasser le retard maximal lags_max (%d)",
      cfg$arglag_degree, cfg$lags_max
    ))
  }
  if (cfg$argvar_df < 1) stop("argvar_df doit être au moins 1")
  dlnm::crossbasis(
    x,
    lag = cfg$lags_max,
    argvar = list(fun = cfg$argvar_fun, df = cfg$argvar_df),
    arglag = list(fun = cfg$arglag_fun, degree = cfg$arglag_degree)
  )
}

#' Données d'un département exportées par src/models/prepare_dlnm_data.py.
lire_departement <- function(departement, dossier = "data/dlnm") {
  chemin <- file.path(dossier, sprintf("dept_%s.csv", departement))
  if (!file.exists(chemin)) stop("fichier introuvable : ", chemin, " (lancer prepare_dlnm_data.py)")
  donnees <- utils::read.csv(chemin, stringsAsFactors = FALSE)
  donnees[order(donnees$time), ]
}

#' Modèle complet de PULMO-027 pour un polluant (sans pollen ni periode_covid).
ajuster_modele <- function(donnees, polluant, cfg) {
  cb_polluant <- build_crossbasis(donnees[[polluant]], cfg)
  cb_temperature <- build_crossbasis(donnees$temperature_mean, cfg)
  nb_annees <- nrow(donnees) / SEMAINES_PAR_AN
  df_temps <- max(1, round(cfg$time_df_per_year * nb_annees))
  modele <- stats::glm(
    log(taux_asthme + 1) ~ cb_polluant + cb_temperature + splines::ns(humidity_mean, df = 3) +
      splines::ns(time, df = df_temps) + ira_lag0 + vacances + ferie,
    family = stats::gaussian(), data = donnees
  )
  list(modele = modele, cb_polluant = cb_polluant, cb_temperature = cb_temperature, df_temps = df_temps)
}

#' Nombre de paramètres estimés (coefficients non NA, plus la variance résiduelle).
nombre_parametres <- function(modele) {
  sum(!is.na(stats::coef(modele))) + 1
}

#' AIC des 18 combinaisons × 3 polluants sur un département.
grille_aic <- function(donnees, cfg, departement = "75") {
  combinaisons <- expand.grid(
    argvar_df = GRILLE_ARGVAR_DF, arglag_degree = GRILLE_ARGLAG_DEGREE,
    time_df_per_year = GRILLE_TIME_DF
  )
  lignes <- list()
  for (i in seq_len(nrow(combinaisons))) {
    cfg_i <- utils::modifyList(cfg, as.list(combinaisons[i, ]))
    for (nom in names(POLLUANTS)) {
      ajuste <- ajuster_modele(donnees, POLLUANTS[[nom]], cfg_i)
      m <- ajuste$modele
      n_obs <- stats::nobs(m)
      n_params <- nombre_parametres(m)
      lignes[[length(lignes) + 1]] <- data.frame(
        dept = departement, polluant = nom, argvar_df = cfg_i$argvar_df,
        arglag_degree = cfg_i$arglag_degree, time_df_per_year = cfg_i$time_df_per_year,
        df_temps = ajuste$df_temps, n_obs = n_obs, n_params = n_params,
        obs_par_param = round(n_obs / n_params, 2), AIC = round(stats::AIC(m), 3),
        converged = m$converged
      )
    }
  }
  do.call(rbind, lignes)
}

#' Combinaison retenue selon la règle du ticket.
choisir_combinaison <- function(aic) {
  cles <- c("argvar_df", "arglag_degree", "time_df_per_year")
  somme <- stats::aggregate(AIC ~ argvar_df + arglag_degree + time_df_per_year, data = aic, FUN = sum)
  taille <- stats::aggregate(
    cbind(n_params, obs_par_param) ~ argvar_df + arglag_degree + time_df_per_year,
    data = aic, FUN = max
  )
  somme <- merge(somme, taille, by = cles)
  admissibles <- somme[somme$n_params <= PARAMETRES_MAX &
    somme$obs_par_param >= OBSERVATIONS_PAR_PARAMETRE_MIN, ]
  if (nrow(admissibles) == 0) stop("aucune combinaison ne respecte la limite de paramètres")
  minimum <- min(admissibles$AIC)
  proches <- admissibles[admissibles$AIC <= minimum + TOLERANCE_AIC, ]
  proches <- proches[order(proches$n_params, proches$AIC), ]
  choix <- proches[1, ]
  list(
    argvar_df = as.integer(choix$argvar_df), arglag_degree = as.integer(choix$arglag_degree),
    time_df_per_year = as.integer(choix$time_df_per_year), somme_aic = choix$AIC,
    aic_minimum = minimum, n_params = choix$n_params, admissibles = nrow(admissibles),
    tableau = somme[order(somme$AIC), ]
  )
}

#' Écrit les trois paramètres retenus dans config/config.yaml sans toucher au reste du fichier.
ecrire_config <- function(choix, chemin = "config/config.yaml") {
  lignes <- readLines(chemin, encoding = "UTF-8")
  for (cle in c("argvar_df", "arglag_degree", "time_df_per_year")) {
    motif <- sprintf("^(\\s+%s:\\s*)[0-9]+(.*)$", cle)
    trouve <- grepl(motif, lignes)
    if (sum(trouve) != 1) stop("clé ", cle, " introuvable ou multiple dans ", chemin)
    lignes[trouve] <- sub(motif, sprintf("\\1%d\\2", choix[[cle]]), lignes[trouve])
    # le commentaire de time_df_per_year cite la valeur : il est tenu à jour
    lignes[trouve] <- sub("[0-9]+ degr", sprintf("%d degr", choix[[cle]]), lignes[trouve])
  }
  con <- file(chemin, open = "wb")
  on.exit(close(con))
  writeLines(enc2utf8(lignes), con, sep = "\n", useBytes = TRUE)
  invisible(lignes)
}

#' Surface exposition-retard-réponse d'une cross-basis, en pourcentage de variation du taux.
tracer_surface <- function(ajuste, variable, titre, fichier, temperature = FALSE) {
  valeurs <- ajuste$modele$data[[variable]]
  centre <- stats::median(valeurs, na.rm = TRUE)
  niveaux <- seq(min(valeurs, na.rm = TRUE), max(valeurs, na.rm = TRUE), length.out = 25)
  # crosspred retrouve les coefficients par le nom de la cross-basis dans la formule du modèle
  if (temperature) {
    cb_temperature <- ajuste$cb_temperature
    prediction <- dlnm::crosspred(cb_temperature, ajuste$modele, cen = centre, at = niveaux)
  } else {
    cb_polluant <- ajuste$cb_polluant
    prediction <- dlnm::crosspred(cb_polluant, ajuste$modele, cen = centre, at = niveaux)
  }
  grDevices::png(fichier, width = 900, height = 700, res = 110)
  on.exit(grDevices::dev.off())
  graphics::persp(
    x = prediction$predvar, y = seq(0, ncol(prediction$matfit) - 1),
    z = 100 * (exp(prediction$matfit) - 1), theta = 230, phi = 30, ticktype = "detailed",
    col = "lightskyblue", border = "grey40", ltheta = 120, shade = 0.5, xlab = titre,
    ylab = "retard (semaines)", zlab = "variation du taux (%)", cex.axis = 0.7,
    main = sprintf("Surface exposition-retard-réponse, Paris : %s\n(référence : médiane %.1f)", titre, centre)
  )
  invisible(prediction)
}

#' Documentation du choix.
ecrire_documentation <- function(aic, choix, nombres, chemin = "docs/dlnm_crossbasis_params.md") {
  fmt <- function(x, d = 1) formatC(x, format = "f", digits = d, decimal.mark = ",")
  t <- choix$tableau
  lignes <- c(
    "# Paramétrage des cross-basis du DLNM",
    "",
    "Document produit par `Rscript src/models/dlnm_crossbasis.R` (ticket PULMO-026). Ne pas modifier",
    "à la main : relancer le script.",
    "",
    "## Méthode",
    "",
    "- **Cross-basis** : `dlnm::crossbasis(x, lag = 4, argvar = list(fun = 'ns', df = argvar_df),",
    "  arglag = list(fun = 'poly', degree = arglag_degree))`, construite par `build_crossbasis(x, cfg)`",
    "  pour chaque département ; elle compte argvar_df × (arglag_degree + 1) colonnes.",
    "- **Modèle comparé** (celui de PULMO-027, sans pollen ni `periode_covid`) :",
    "  `glm(log(taux_asthme + 1) ~ cb.polluant + cb.temperature + ns(humidity_mean, df = 3) +",
    "  ns(time, df = time_df_per_year × nb_annees) + ira_lag0 + vacances + ferie, family = gaussian())`,",
    "  la cross-basis de température utilisant la même combinaison que celle du polluant.",
    sprintf(
      "- **Données** : département 75, %d semaines (%s observations après les %d semaines sans retards complets).",
      nombres$n_semaines, nombres$n_obs, nombres$lags_max
    ),
    sprintf(
      paste0(
        "- **Grille** : argvar_df ∈ {2, 3, 4} × arglag_degree ∈ {1, 2} × time_df_per_year ∈ {2, 3, 4}, ",
        "soit 18 combinaisons × 3 polluants = %d modèles (`models/crossbasis_aic.csv`)."
      ),
      nrow(aic)
    ),
    sprintf(
      paste0(
        "- **Règle** : parmi les combinaisons d'au plus %d paramètres et d'au moins %d observations par ",
        "paramètre (%d admissibles sur 18), retenir celle qui minimise la somme des AIC des trois polluants, ",
        "ou la plus simple à moins de %d points d'AIC."
      ),
      PARAMETRES_MAX, OBSERVATIONS_PAR_PARAMETRE_MIN, choix$admissibles, TOLERANCE_AIC
    ),
    "",
    "## Somme des AIC des trois polluants",
    "",
    paste0(
      "| argvar_df | arglag_degree | time_df_per_year | Somme des AIC | Écart au minimum | Paramètres | ",
      "Observations par paramètre | Admissible |"
    ),
    "|---|---|---|---|---|---|---|---|",
    sprintf(
      "| %d | %d | %d | %s | %s | %d | %s | %s |",
      as.integer(t$argvar_df), as.integer(t$arglag_degree), as.integer(t$time_df_per_year), fmt(t$AIC),
      fmt(t$AIC - min(t$AIC)), as.integer(t$n_params), fmt(t$obs_par_param),
      ifelse(t$n_params <= PARAMETRES_MAX & t$obs_par_param >= OBSERVATIONS_PAR_PARAMETRE_MIN, "oui", "non")
    ),
    "",
    "## AIC par polluant pour la combinaison retenue",
    "",
    "| Polluant | AIC | Paramètres | Observations |",
    "|---|---|---|---|",
    with(
      aic[aic$argvar_df == choix$argvar_df & aic$arglag_degree == choix$arglag_degree &
        aic$time_df_per_year == choix$time_df_per_year, ],
      sprintf("| %s | %s | %d | %d |", polluant, fmt(AIC), as.integer(n_params), as.integer(n_obs))
    ),
    "",
    "## Combinaison retenue",
    "",
    sprintf(
      "**argvar_df = %d, arglag_degree = %d, time_df_per_year = %d**, écrits dans `config/config.yaml`.",
      choix$argvar_df, choix$arglag_degree, choix$time_df_per_year
    ),
    "",
    sprintf(
      "- Somme des AIC : %s ; minimum parmi les combinaisons admissibles : %s (écart %s).",
      fmt(choix$somme_aic), fmt(choix$aic_minimum), fmt(choix$somme_aic - choix$aic_minimum)
    ),
    sprintf(
      paste0(
        "- Le modèle retenu compte **%d paramètres** pour %s observations, soit %s observations par ",
        "paramètre (limites : au plus %d paramètres, au moins %d observations par paramètre)."
      ),
      as.integer(choix$n_params), nombres$n_obs, fmt(nombres$n_obs / choix$n_params), PARAMETRES_MAX,
      OBSERVATIONS_PAR_PARAMETRE_MIN
    ),
    sprintf(
      "- Chaque cross-basis compte %d colonnes ; la spline du temps %d degrés de liberté.",
      choix$argvar_df * (choix$arglag_degree + 1), nombres$df_temps
    ),
    "- Le choix est fait sur Paris seulement et appliqué aux 8 départements (PULMO-027). L'AIC compare des",
    "  ajustements ; il ne garantit pas l'absence de confusion résiduelle, que les diagnostics de PULMO-027",
    "  et les analyses de sensibilité de PULMO-031 vérifient.",
    "",
    "## Surfaces exposition-retard-réponse",
    "",
    "Variation du taux d'asthme (en %) selon le niveau d'exposition et le retard, par rapport à la médiane",
    "de Paris, pour le modèle retenu. Ce sont des illustrations ; les effets sont estimés et testés dans",
    "PULMO-027 et PULMO-028.",
    "",
    sprintf("![%s](figures/crossbasis_%s.png)", c("PM2.5", "NO2", "O3", "Température"),
            c("pm25", "no2", "o3", "temperature")),
    ""
  )
  con <- file(chemin, open = "wb")
  on.exit(close(con))
  writeLines(enc2utf8(lignes), con, sep = "\n", useBytes = TRUE)
  invisible(lignes)
}

main <- function() {
  debut <- Sys.time()
  cfg <- lire_config()
  donnees <- lire_departement("75")
  aic <- grille_aic(donnees, cfg)
  if (!all(aic$converged)) stop("au moins un modèle n'a pas convergé")
  dir.create("models", showWarnings = FALSE)
  utils::write.csv(aic, "models/crossbasis_aic.csv", row.names = FALSE)
  choix <- choisir_combinaison(aic)
  ecrire_config(choix)
  # config.example.yaml doit rester identique à config.yaml (tests/test_config.py)
  if (file.exists("config.example.yaml")) ecrire_config(choix, "config.example.yaml")
  cfg_retenu <- utils::modifyList(cfg, choix[c("argvar_df", "arglag_degree", "time_df_per_year")])
  ajustes <- lapply(POLLUANTS, function(p) ajuster_modele(donnees, p, cfg_retenu))
  for (nom in names(POLLUANTS)) {
    saveRDS(ajustes[[nom]]$cb_polluant, sprintf("models/crossbasis_75_%s.rds", nom))
  }
  saveRDS(ajustes$pm25$cb_temperature, "models/crossbasis_75_temperature.rds")
  dir.create("docs/figures", showWarnings = FALSE, recursive = TRUE)
  titres <- c(pm25 = "PM2.5 (µg/m³)", no2 = "NO2 (µg/m³)", o3 = "O3 (µg/m³)")
  for (nom in names(POLLUANTS)) {
    tracer_surface(ajustes[[nom]], POLLUANTS[[nom]], titres[[nom]], sprintf("docs/figures/crossbasis_%s.png", nom))
  }
  tracer_surface(ajustes$pm25, "temperature_mean", "Température (°C)", "docs/figures/crossbasis_temperature.png",
                 temperature = TRUE)
  nombres <- list(
    n_semaines = nrow(donnees), n_obs = stats::nobs(ajustes$pm25$modele), lags_max = cfg$lags_max,
    df_temps = ajustes$pm25$df_temps
  )
  ecrire_documentation(aic, choix, nombres)
  message(sprintf(
    "%d modèles comparés ; retenu : argvar_df = %d, arglag_degree = %d, time_df_per_year = %d (%d paramètres) ; %.0f s",
    nrow(aic), choix$argvar_df, choix$arglag_degree, choix$time_df_per_year, as.integer(choix$n_params),
    as.numeric(difftime(Sys.time(), debut, units = "secs"))
  ))
  invisible(choix)
}

if (sys.nframe() == 0) {
  main()
}

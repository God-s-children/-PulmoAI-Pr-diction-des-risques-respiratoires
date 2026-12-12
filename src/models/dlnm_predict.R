# Prédictions des 24 modèles DLNM et courbes exposition-réponse (ticket PULMO-028).
#
# Utilisation, depuis la racine du projet : Rscript src/models/dlnm_predict.R
#
# 1. Niveau de référence commun (cen) de chaque polluant : 5e centile régional, calculé sur les
#    séries hebdomadaires des 8 départements réunies (data/dlnm/dept_*.csv), écrit dans
#    config/config.yaml (dlnm.cen) et justifié dans docs/dlnm_reference.md, avec la comparaison
#    aux valeurs guides 2021 de l'OMS.
# 2. Pour chacun des 24 modèles de PULMO-027 : dlnm::crosspred(cb, modèle, cen = référence,
#    at = 50 niveaux du minimum au 95e centile du département, bylag = 0,2, cumul = TRUE).
#    Le modèle porte sur log(taux_asthme + 1) : l'effet est exprimé en multiplicateur exp(fit),
#    égal à 1 au niveau de référence.
# 3. Sorties par modèle : models/dlnm_predictions_dept<code>_<polluant>.csv et trois figures
#    docs/figures/dlnm_{overall,3d,lags}_dept<code>_<polluant>.png.

if (!exists("build_crossbasis", mode = "function")) {
  source(file.path("src", "models", "dlnm_crossbasis.R"))
}

NIVEAUX <- 50
PAS_RETARD <- 0.2
CENTILE_REFERENCE <- 0.05
CENTILE_HAUT <- 0.95
OMS_2021 <- c(pm25 = 5, no2 = 10, o3 = NA)  # valeurs guides annuelles ; pas de valeur annuelle pour O3
NOMS_AFFICHES <- c(pm25 = "PM2.5", no2 = "NO2", o3 = "O3")

#' Séries hebdomadaires des départements réunies.
lire_tous_departements <- function(departements, dossier = "data/dlnm") {
  donnees <- lapply(departements, function(d) cbind(lire_departement(d, dossier), dept = d))
  do.call(rbind, donnees)
}

#' Niveau de référence de chaque polluant : 5e centile régional, arrondi à 0,1 µg/m³.
references_regionales <- function(tous) {
  vapply(POLLUANTS, function(p) round(unname(stats::quantile(tous[[p]], CENTILE_REFERENCE, na.rm = TRUE)), 1),
         numeric(1))
}

#' Écrit les niveaux de référence dans la section dlnm.cen de config/config.yaml.
ecrire_references <- function(references, chemin = "config/config.yaml") {
  if (!file.exists(chemin)) stop("fichier de configuration introuvable : ", chemin)
  lignes <- readLines(chemin, encoding = "UTF-8")
  debut <- grep("^\\s+cen:\\s*$", lignes)
  if (length(debut) != 1) stop("section dlnm.cen introuvable dans ", chemin)
  for (nom in names(references)) {
    motif <- sprintf("^(\\s+%s:\\s*)[0-9.]+(.*)$", nom)
    position <- debut + which(grepl(motif, lignes[(debut + 1):min(length(lignes), debut + 5)]))
    if (length(position) != 1) stop("clé cen.", nom, " introuvable dans ", chemin)
    lignes[position] <- sub(motif, sprintf("\\1%.1f\\2", references[[nom]]), lignes[position])
  }
  commentaires <- grep("Valeurs provisoires|PULMO-028 les remplacera", lignes)
  if (length(commentaires) > 0) {
    commentaire <- "  # 5e centile régional (8 départements, PULMO-028), voir docs/dlnm_reference.md."
    Encoding(commentaire) <- "UTF-8"  # le fichier source est en UTF-8, quelle que soit la locale
    lignes[commentaires[1]] <- commentaire
    lignes <- lignes[-commentaires[-1]]
  }
  con <- file(chemin, open = "wb")
  on.exit(close(con))
  writeLines(enc2utf8(lignes), con, sep = "\n", useBytes = TRUE)
  invisible(lignes)
}

#' Documentation du niveau de référence.
ecrire_reference_doc <- function(references, tous, chemin = "docs/dlnm_reference.md") {
  fmt <- function(x, d = 1) formatC(x, format = "f", digits = d, decimal.mark = ",")
  lignes_tableau <- vapply(names(POLLUANTS), function(nom) {
    x <- tous[[POLLUANTS[[nom]]]]
    oms <- OMS_2021[[nom]]
    dans_plage <- !is.na(oms) && oms >= min(x, na.rm = TRUE) && oms <= max(x, na.rm = TRUE)
    sprintf(
      "| %s | %s | %s à %s | %s | %s | %s |", NOMS_AFFICHES[[nom]], fmt(references[[nom]]),
      fmt(min(x, na.rm = TRUE)), fmt(max(x, na.rm = TRUE)), fmt(stats::median(x, na.rm = TRUE)),
      if (is.na(oms)) "pas de valeur annuelle" else fmt(oms),
      if (is.na(oms)) "sans objet" else if (dans_plage) "oui" else "non"
    )
  }, character(1))
  lignes <- c(
    "# Niveau de référence des prédictions DLNM",
    "",
    "Document produit par `Rscript src/models/dlnm_predict.R` (ticket PULMO-028). Ne pas modifier à la main.",
    "",
    "Avec une spline sur l'exposition, un effet DLNM se lit toujours par rapport à un niveau de référence",
    "(argument `cen` de `dlnm::crosspred`) : l'effet vaut 1 (multiplicateur) à ce niveau. Pour que les courbes",
    "des 8 départements soient comparables et puissent être combinées par méta-analyse, la référence est",
    "**la même pour tous les départements**.",
    "",
    sprintf(
      paste(
        "**Choix** : le 5e centile régional de chaque polluant, calculé sur les %d semaines × départements",
        "de `data/dlnm/dept_*.csv` (%s à %s). C'est un niveau bas mais observé partout : les effets se lisent",
        "comme l'excès de risque par rapport à une semaine peu polluée de la région, sans extrapoler la spline",
        "hors des données."
      ),
      nrow(tous), min(tous$semaine), max(tous$semaine)
    ),
    "",
    paste0(
      "| Polluant | Référence (5e centile régional, µg/m³) | Plage observée | Médiane | ",
      "Valeur guide OMS 2021 | Dans la plage observée |"
    ),
    "|---|---|---|---|---|---|",
    lignes_tableau,
    "",
    "Les valeurs guides annuelles de l'OMS (2021) sont de 5 µg/m³ pour les PM2.5 et 10 µg/m³ pour le NO2 ;",
    "l'OMS ne fixe pas de valeur annuelle pour l'ozone (seulement une valeur de pic saisonnier). Quand la",
    "valeur guide tombe dans la plage observée, une analyse complémentaire avec cette référence reste",
    "possible ; elle n'est pas faite ici, le 5e centile régional étant la référence du projet.",
    "",
    "Les valeurs sont écrites dans `config/config.yaml` (`dlnm.cen`), où les lisent les scripts suivants",
    "(PULMO-029 pour les multiplicateurs, méta-analyse).",
    ""
  )
  con <- file(chemin, open = "wb")
  on.exit(close(con))
  writeLines(enc2utf8(lignes), con, sep = "\n", useBytes = TRUE)
  invisible(lignes)
}

#' Prédictions d'un modèle : 50 niveaux du minimum au 95e centile du département.
predire <- function(ajuste, reference) {
  x <- ajuste$modele$data[[ajuste$polluant]]
  niveaux <- seq(min(x, na.rm = TRUE), stats::quantile(x, CENTILE_HAUT, na.rm = TRUE), length.out = NIVEAUX)
  cb_polluant <- ajuste$cb_polluant  # crosspred retrouve les coefficients par ce nom
  dlnm::crosspred(cb_polluant, ajuste$modele, cen = reference, at = niveaux, bylag = PAS_RETARD, cumul = TRUE)
}

#' Table des prédictions : effet par retard (pas de 0,2) et effet cumulé, en multiplicateurs.
table_predictions <- function(prediction) {
  retards <- as.numeric(sub("lag", "", colnames(prediction$matfit)))
  par_retard <- data.frame(
    exposition = rep(prediction$predvar, times = length(retards)),
    retard = rep(retards, each = length(prediction$predvar)),
    type = "retard",
    effet = exp(as.vector(prediction$matfit)),
    ci_lower = exp(as.vector(prediction$matlow)),
    ci_upper = exp(as.vector(prediction$mathigh))
  )
  cumule <- data.frame(
    exposition = prediction$predvar, retard = NA_real_, type = "cumule_0_4",
    effet = exp(prediction$allfit), ci_lower = exp(prediction$alllow), ci_upper = exp(prediction$allhigh)
  )
  rbind(par_retard, cumule)
}

#' Courbe de l'effet cumulé sur 0 à 4 semaines.
tracer_cumule <- function(prediction, reference, titre, fichier) {
  grDevices::png(fichier, width = 900, height = 600, res = 110)
  on.exit(grDevices::dev.off())
  x <- prediction$predvar
  graphics::plot(x, exp(prediction$allfit), type = "n", ylim = range(exp(c(prediction$alllow, prediction$allhigh))),
                 xlab = sprintf("%s (µg/m³)", titre), ylab = "multiplicateur du taux (cumulé 0 à 4 semaines)",
                 main = sprintf("Effet cumulé : %s", titre))
  graphics::polygon(c(x, rev(x)), exp(c(prediction$alllow, rev(prediction$allhigh))), col = "grey85", border = NA)
  graphics::lines(x, exp(prediction$allfit), lwd = 2, col = "firebrick")
  graphics::abline(h = 1, lty = 2)
  graphics::abline(v = reference, lty = 3, col = "navy")
  graphics::legend("topleft", c("effet cumulé", "IC à 95 %", sprintf("référence %.1f µg/m³", reference)),
                   lty = c(1, NA, 3), lwd = c(2, NA, 1), pch = c(NA, 15, NA), col = c("firebrick", "grey85", "navy"),
                   bty = "n", cex = 0.8)
  invisible(fichier)
}

#' Surface en trois dimensions exposition × retard (theta = 240, phi = 40).
tracer_3d <- function(prediction, titre, fichier) {
  grDevices::png(fichier, width = 900, height = 700, res = 110)
  on.exit(grDevices::dev.off())
  retards <- as.numeric(sub("lag", "", colnames(prediction$matfit)))
  graphics::persp(
    x = prediction$predvar, y = retards, z = exp(prediction$matfit), theta = 240, phi = 40,
    ticktype = "detailed", col = "lightskyblue", border = "grey40", shade = 0.4, ltheta = 120,
    xlab = sprintf("%s (µg/m³)", titre), ylab = "retard (semaines)", zlab = "multiplicateur", cex.axis = 0.7,
    main = sprintf("Surface exposition-retard-réponse : %s", titre)
  )
  invisible(fichier)
}

#' Effet par retard aux 25e, 50e et 75e centiles d'exposition du département.
tracer_retards <- function(ajuste, reference, titre, fichier) {
  x <- ajuste$modele$data[[ajuste$polluant]]
  centiles <- stats::quantile(x, c(0.25, 0.5, 0.75), na.rm = TRUE)
  cb_polluant <- ajuste$cb_polluant
  prediction <- dlnm::crosspred(cb_polluant, ajuste$modele, cen = reference, at = centiles, bylag = PAS_RETARD)
  retards <- as.numeric(sub("lag", "", colnames(prediction$matfit)))
  grDevices::png(fichier, width = 900, height = 600, res = 110)
  on.exit(grDevices::dev.off())
  couleurs <- c("steelblue", "darkorange", "firebrick")
  graphics::matplot(retards, t(exp(prediction$matfit)), type = "l", lty = 1, lwd = 2, col = couleurs,
                    ylim = range(exp(c(prediction$matlow, prediction$mathigh))), xlab = "retard (semaines)",
                    ylab = "multiplicateur du taux", main = sprintf("Effet par retard : %s", titre))
  for (k in seq_along(centiles)) {
    graphics::lines(retards, exp(prediction$matlow[k, ]), lty = 3, col = couleurs[k])
    graphics::lines(retards, exp(prediction$mathigh[k, ]), lty = 3, col = couleurs[k])
  }
  graphics::abline(h = 1, lty = 2)
  graphics::legend("topright", sprintf("%s centile : %.1f µg/m³", c("25e", "50e", "75e"), centiles),
                   col = couleurs, lwd = 2, bty = "n", cex = 0.8)
  invisible(prediction)
}

main_predict <- function(chemin_config = "config/config.yaml") {
  debut <- Sys.time()
  texte <- readLines(chemin_config, encoding = "UTF-8", warn = FALSE)
  departements <- vapply(yaml::yaml.load(paste(texte, collapse = "\n"))$departements, as.character, character(1))
  tous <- lire_tous_departements(departements)
  references <- references_regionales(tous)
  ecrire_references(references, chemin_config)
  # config.example.yaml doit rester identique à config.yaml (tests/test_config.py)
  exemple <- file.path(dirname(dirname(chemin_config)), "config.example.yaml")
  if (file.exists(exemple)) ecrire_references(references, exemple)
  dir.create("docs/figures", showWarnings = FALSE, recursive = TRUE)
  ecrire_reference_doc(references, tous)
  cfg <- lire_config(chemin_config)
  for (departement in departements) {
    for (nom in names(POLLUANTS)) {
      fichier <- sprintf("models/dlnm_dept%s_%s.rds", departement, nom)
      if (!file.exists(fichier)) stop("modèle introuvable : ", fichier, " (lancer src/models/dlnm_fit.R)")
      ajuste <- readRDS(fichier)
      reference <- cfg$cen[[nom]]
      prediction <- predire(ajuste, reference)
      suffixe <- sprintf("dept%s_%s", departement, nom)
      titre <- sprintf("%s, département %s", NOMS_AFFICHES[[nom]], departement)
      utils::write.csv(table_predictions(prediction), sprintf("models/dlnm_predictions_%s.csv", suffixe),
                       row.names = FALSE)
      tracer_cumule(prediction, reference, titre, sprintf("docs/figures/dlnm_overall_%s.png", suffixe))
      tracer_3d(prediction, titre, sprintf("docs/figures/dlnm_3d_%s.png", suffixe))
      tracer_retards(ajuste, reference, titre, sprintf("docs/figures/dlnm_lags_%s.png", suffixe))
    }
  }
  message(sprintf(
    "Références (5e centile régional) : %s ; %d modèles prédits ; %.0f s",
    paste(sprintf("%s = %.1f", names(references), references), collapse = ", "),
    length(departements) * length(POLLUANTS), as.numeric(difftime(Sys.time(), debut, units = "secs"))
  ))
  invisible(references)
}

if (sys.nframe() == 0) {
  main_predict()
}

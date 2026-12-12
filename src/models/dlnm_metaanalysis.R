# Méta-analyse des effets DLNM des 8 départements (ticket PULMO-030).
#
# Utilisation, depuis la racine du projet : Rscript src/models/dlnm_metaanalysis.R
#
# 1. Effets linéaires : pour chaque polluant, les effets cumulés sur 0 à 4 semaines pour +10 µg/m³
#    des 8 départements (cumul_log et cumul_se de models/dlnm_rr_<polluant>.csv, PULMO-029) sont
#    combinés par metafor::rma(method = "REML", test = "knha"), à effets aléatoires avec la
#    correction de Knapp et Hartung, et comparés au modèle à effet fixe (inverse de la variance).
#    Hétérogénéité : Q de Cochran (7 degrés de liberté), I² = max(0, (Q - ddl) / Q) × 100, tau².
# 2. Courbes : chaque modèle spline de PULMO-027 est réduit à sa courbe cumulée par
#    dlnm::crossreduce, au niveau de référence de PULMO-028 ; les coefficients des 8 départements
#    sont combinés par mixmeta::mixmeta (REML) et la courbe régionale est prédite sur une base
#    dont les nœuds sont placés aux centiles moyens des nœuds départementaux, appliqués à la
#    distribution régionale (approche de Gasparrini pour les études multi-villes).
#
# Sorties : models/dlnm_meta_<polluant>.csv (3), docs/figures/dlnm_forest_<polluant>.png (3),
# docs/figures/dlnm_meta_curve_<polluant>.png (3) et docs/dlnm_meta_report.md.

if (!exists("build_crossbasis", mode = "function")) {
  source(file.path("src", "models", "dlnm_crossbasis.R"))
}
if (!exists("lire_tous_departements", mode = "function")) {
  source(file.path("src", "models", "dlnm_predict.R"))
}

SEUILS_I2 <- c(faible = 25, moderee = 50)
NIVEAUX_COURBE <- 50

#' Lecture des effets cumulés linéaires d'un polluant (PULMO-029).
lire_effets <- function(nom, dossier = "models") {
  chemin <- file.path(dossier, sprintf("dlnm_rr_%s.csv", nom))
  if (!file.exists(chemin)) stop("fichier introuvable : ", chemin, " (lancer src/models/dlnm_rr.R)")
  effets <- utils::read.csv(chemin)
  manquantes <- setdiff(c("dept", "cumul_log", "cumul_se"), names(effets))
  if (length(manquantes) > 0) stop("colonnes manquantes dans ", chemin, " : ", paste(manquantes, collapse = ", "))
  effets$dept <- as.character(effets$dept)
  effets
}

#' I² de Higgins et Thompson à partir de Q et de ses degrés de liberté, borné à 0.
indice_i2 <- function(q, ddl) {
  if (q <= 0) return(0)
  max(0, (q - ddl) / q) * 100
}

#' Lecture de l'hétérogénéité selon I².
lecture_i2 <- function(i2) {
  if (i2 < SEUILS_I2[["faible"]]) "faible" else if (i2 <= SEUILS_I2[["moderee"]]) "modérée" else "substantielle"
}

#' Méta-analyses à effets aléatoires (REML, Knapp et Hartung) et à effet fixe d'un polluant.
meta_polluant <- function(effets, nom) {
  aleatoire <- metafor::rma(yi = effets$cumul_log, sei = effets$cumul_se, method = "REML", test = "knha",
                            slab = paste("Dép.", effets$dept), control = list(maxiter = 1000, stepadj = 0.5))
  fixe <- metafor::rma(yi = effets$cumul_log, sei = effets$cumul_se, method = "FE")
  ddl <- aleatoire$k - 1
  ligne <- data.frame(
    polluant = nom, k = aleatoire$k,
    pooled_rr = exp(as.numeric(aleatoire$b)), pooled_ci_lower = exp(aleatoire$ci.lb),
    pooled_ci_upper = exp(aleatoire$ci.ub), pooled_p = aleatoire$pval,
    Q = aleatoire$QE, Q_df = ddl, Q_p = aleatoire$QEp, I2 = indice_i2(aleatoire$QE, ddl), tau2 = aleatoire$tau2,
    fe_rr = exp(as.numeric(fixe$b)), fe_ci_lower = exp(fixe$ci.lb), fe_ci_upper = exp(fixe$ci.ub),
    converged = is.finite(aleatoire$tau2) && is.finite(aleatoire$se)
  )
  if (!ligne$converged) stop("la méta-analyse à effets aléatoires n'a pas convergé pour ", nom)
  list(ligne = ligne, modele = aleatoire)
}

#' Diagramme en forêt sur l'échelle des multiplicateurs pour +10 µg/m³.
tracer_forest <- function(modele, nom, fichier) {
  grDevices::png(fichier, width = 1000, height = 650, res = 110)
  on.exit(grDevices::dev.off())
  metafor::forest(
    modele, atransf = exp, refline = 0, header = c("Département", "Multiplicateur [IC 95 %]"),
    xlab = sprintf("Multiplicateur du taux pour +10 µg/m³ de %s (cumulé 0 à 4 semaines)", NOMS_AFFICHES[[nom]]),
    mlab = "Effet combiné (REML, Knapp et Hartung)", digits = 3, cex = 0.85
  )
  invisible(fichier)
}

#' Base régionale : nœuds aux centiles moyens des nœuds départementaux, appliqués à la région.
base_regionale <- function(bases, series, regionale) {
  argvar <- attr(bases[[1]], "argvar")
  noeuds <- NULL
  if (length(argvar$knots) > 0) {
    # une ligne par nœud, une colonne par département (matrix() garde deux dimensions avec un seul nœud)
    centiles <- rowMeans(matrix(vapply(seq_along(bases), function(i) {
      stats::ecdf(series[[i]])(attr(bases[[i]], "argvar")$knots)
    }, numeric(length(argvar$knots))), nrow = length(argvar$knots)))
    noeuds <- unname(stats::quantile(regionale, centiles, na.rm = TRUE))
  }
  list(fun = argvar$fun, knots = noeuds, Boundary.knots = range(regionale, na.rm = TRUE),
       intercept = isTRUE(argvar$intercept))
}

#' Courbe exposition-réponse régionale : crossreduce par département, puis mixmeta.
courbe_regionale <- function(departements, nom, reference, tous, dossier = "models") {
  colonne <- POLLUANTS[[nom]]
  coefs <- list()
  vcovs <- list()
  bases <- list()
  series <- list()
  for (departement in departements) {
    fichier <- file.path(dossier, sprintf("dlnm_dept%s_%s.rds", departement, nom))
    if (!file.exists(fichier)) stop("modèle introuvable : ", fichier, " (lancer src/models/dlnm_fit.R)")
    ajuste <- readRDS(fichier)
    cb_polluant <- ajuste$cb_polluant  # crossreduce retrouve les coefficients par ce nom
    reduit <- dlnm::crossreduce(cb_polluant, ajuste$modele, type = "overall", cen = reference)
    coefs[[departement]] <- stats::coef(reduit)
    vcovs[[departement]] <- stats::vcov(reduit)
    bases[[departement]] <- cb_polluant
    series[[departement]] <- tous[[colonne]][tous$dept == departement]
  }
  y <- do.call(rbind, coefs)
  meta <- mixmeta::mixmeta(y ~ 1, S = vcovs, method = "reml")
  argvar <- base_regionale(bases, series, tous[[colonne]])
  grille <- seq(min(tous[[colonne]], na.rm = TRUE), stats::quantile(tous[[colonne]], CENTILE_HAUT, na.rm = TRUE),
                length.out = NIVEAUX_COURBE)
  base <- do.call(dlnm::onebasis, c(list(x = grille), argvar))
  prediction <- dlnm::crosspred(base, coef = stats::coef(meta), vcov = stats::vcov(meta), model.link = "log",
                                at = grille, cen = reference)
  list(prediction = prediction, meta = meta, converged = isTRUE(meta$converged))
}

#' Tracé de la courbe régionale.
tracer_courbe_meta <- function(courbe, nom, reference, fichier) {
  p <- courbe$prediction
  grDevices::png(fichier, width = 900, height = 600, res = 110)
  on.exit(grDevices::dev.off())
  x <- p$predvar
  graphics::plot(x, p$allRRfit, type = "n", ylim = range(c(p$allRRlow, p$allRRhigh)),
                 xlab = sprintf("%s (µg/m³)", NOMS_AFFICHES[[nom]]),
                 ylab = "multiplicateur du taux (cumulé 0 à 4 semaines)",
                 main = sprintf("Courbe régionale (8 départements, mixmeta) : %s", NOMS_AFFICHES[[nom]]))
  graphics::polygon(c(x, rev(x)), c(p$allRRlow, rev(p$allRRhigh)), col = "grey85", border = NA)
  graphics::lines(x, p$allRRfit, lwd = 2, col = "firebrick")
  graphics::abline(h = 1, lty = 2)
  graphics::abline(v = reference, lty = 3, col = "navy")
  graphics::legend("topleft", c("courbe combinée", "IC à 95 %", sprintf("référence %.1f µg/m³", reference)),
                   lty = c(1, NA, 3), lwd = c(2, NA, 1), pch = c(NA, 15, NA), col = c("firebrick", "grey85", "navy"),
                   bty = "n", cex = 0.8)
  invisible(fichier)
}

#' Rapport de méta-analyse.
ecrire_rapport_meta <- function(lignes_meta, courbes, chemin = "docs/dlnm_meta_report.md") {
  fmt <- function(x, d = 3) formatC(x, format = "f", digits = d, decimal.mark = ",")
  fmt_p <- function(p) ifelse(p < 0.001, "< 0,001", fmt(p, 3))
  t <- do.call(rbind, lignes_meta)
  tableau <- c(
    paste0("| Polluant | Multiplicateur combiné (aléatoire) | IC 95 % | Effet fixe | IC 95 % | Q (ddl) | ",
           "p de Q | I² | Hétérogénéité | tau² |"),
    "|---|---|---|---|---|---|---|---|---|---|",
    sprintf(
      "| %s | %s | %s à %s | %s | %s à %s | %s (%d) | %s | %s %% | %s | %s |",
      NOMS_AFFICHES[t$polluant], fmt(t$pooled_rr), fmt(t$pooled_ci_lower), fmt(t$pooled_ci_upper),
      fmt(t$fe_rr), fmt(t$fe_ci_lower), fmt(t$fe_ci_upper), fmt(t$Q, 2), as.integer(t$Q_df), fmt_p(t$Q_p),
      fmt(t$I2, 1), vapply(t$I2, lecture_i2, character(1)),
      trimws(formatC(t$tau2, format = "g", digits = 3, decimal.mark = ","))
    )
  )
  lecture <- vapply(seq_len(nrow(t)), function(i) {
    sprintf(
      "- **%s** : Q = %s pour %d degrés de liberté (p %s), %s ; I² = %s %%, hétérogénéité %s.",
      NOMS_AFFICHES[[t$polluant[i]]], fmt(t$Q[i], 2), as.integer(t$Q_df[i]),
      if (t$Q_p[i] < 0.001) "< 0,001" else paste("=", fmt(t$Q_p[i], 3)),
      if (t$Q_p[i] < 0.05) "hétérogénéité significative au seuil de 5 %" else "pas d'hétérogénéité significative",
      fmt(t$I2[i], 1), lecture_i2(t$I2[i])
    )
  }, character(1))
  lignes <- c(
    "# Méta-analyse des effets DLNM sur les 8 départements",
    "",
    "Document produit par `Rscript src/models/dlnm_metaanalysis.R` (ticket PULMO-030). Ne pas modifier à la main.",
    "",
    "## Méthode",
    "",
    "Pour chaque polluant, les effets cumulés sur 0 à 4 semaines pour +10 µg/m³ des modèles à exposition",
    "linéaire (PULMO-029, `cumul_log` et `cumul_se`) sont combinés par une méta-analyse à effets aléatoires",
    "(`metafor::rma`, méthode REML, correction de Knapp et Hartung `test = \"knha\"`, recommandée avec",
    "seulement 8 départements), comparée au modèle à effet fixe pondéré par l'inverse de la variance.",
    "Les multiplicateurs sont des multiplicateurs de taux et non des risques relatifs stricts",
    "(voir `docs/dlnm_rr_interpretation.md`).",
    "",
    "## Résultats",
    "",
    tableau,
    "",
    "## Hétérogénéité",
    "",
    lecture,
    "",
    "Lecture du test de Cochran : une valeur p inférieure à 0,05 signifie une hétérogénéité significative entre",
    "départements. Avec 8 départements, ce test a peu de puissance : une valeur p supérieure à 0,05 ne prouve pas",
    "que les effets sont homogènes.",
    "",
    "Lecture de I², calculé comme (Q moins les degrés de liberté) divisé par Q, multiplié par 100 et borné à 0 :",
    "hétérogénéité faible en dessous de 25 %, modérée de 25 à 50 %, substantielle au-dessus de 50 %.",
    "",
    "## Courbes régionales",
    "",
    "Chaque modèle spline de PULMO-027 est réduit à sa courbe cumulée (`dlnm::crossreduce`) au niveau de",
    "référence de PULMO-028, puis les coefficients des 8 départements sont combinés par `mixmeta::mixmeta`",
    "(REML). La courbe régionale est prédite avec des nœuds placés aux centiles moyens des nœuds",
    "départementaux, appliqués à la distribution régionale.",
    "",
    vapply(names(courbes), function(nom) {
      sprintf("- %s : méta-analyse multivariée %s.", NOMS_AFFICHES[[nom]],
              if (courbes[[nom]]$converged) "convergée" else "non convergée, courbe à lire avec prudence")
    }, character(1)),
    "",
    unlist(lapply(names(courbes), function(nom) {
      c(sprintf("![Diagramme en forêt %s](figures/dlnm_forest_%s.png)", NOMS_AFFICHES[[nom]], nom), "",
        sprintf("![Courbe régionale %s](figures/dlnm_meta_curve_%s.png)", NOMS_AFFICHES[[nom]], nom), "")
    })),
    "## Limites",
    "",
    "- **Non-indépendance partielle des 8 estimations** : les départements partagent des variables régionales",
    "  (incidence des infections respiratoires, vacances scolaires de la zone C, météo voisine) et des masses",
    "  d'air communes. La méta-analyse les traite comme indépendantes, ce qui rend l'intervalle de l'effet",
    "  combiné probablement trop étroit.",
    "- **Peu de départements** : avec 8 estimations, tau² et I² sont estimés de façon imprécise ; la",
    "  correction de Knapp et Hartung en tient compte pour l'effet combiné, pas pour l'hétérogénéité.",
    "- **Héritage des modèles départementaux** : l'autocorrélation des résidus et la confusion saisonnière",
    "  probable des modèles de PULMO-027 (effets très forts pour PM2.5 et NO2, effet protecteur de l'ozone)",
    "  se retrouvent dans l'effet combiné ; leur ampleur est mesurée par les analyses de sensibilité",
    "  (PULMO-031).",
    "- **Différences entre départements** : l'hypothèse d'un écart entre Paris et la petite couronne d'une part,",
    "  la grande couronne d'autre part, n'est pas testée ici ; ce ticket mesure l'hétérogénéité sans l'expliquer.",
    ""
  )
  con <- file(chemin, open = "wb")
  on.exit(close(con))
  writeLines(enc2utf8(lignes), con, sep = "\n", useBytes = TRUE)
  invisible(chemin)
}

main_meta <- function(chemin_config = "config/config.yaml") {
  debut <- Sys.time()
  cfg <- lire_config(chemin_config)
  texte <- readLines(chemin_config, encoding = "UTF-8", warn = FALSE)
  departements <- vapply(yaml::yaml.load(paste(texte, collapse = "\n"))$departements, as.character, character(1))
  tous <- lire_tous_departements(departements)
  dir.create("docs/figures", showWarnings = FALSE, recursive = TRUE)
  lignes_meta <- list()
  courbes <- list()
  for (nom in names(POLLUANTS)) {
    effets <- lire_effets(nom)
    if (!setequal(effets$dept, departements)) stop("départements inattendus dans dlnm_rr_", nom, ".csv")
    resultat <- meta_polluant(effets, nom)
    utils::write.csv(resultat$ligne, sprintf("models/dlnm_meta_%s.csv", nom), row.names = FALSE)
    tracer_forest(resultat$modele, nom, sprintf("docs/figures/dlnm_forest_%s.png", nom))
    reference <- cfg$cen[[nom]]
    courbes[[nom]] <- courbe_regionale(departements, nom, reference, tous)
    tracer_courbe_meta(courbes[[nom]], nom, reference, sprintf("docs/figures/dlnm_meta_curve_%s.png", nom))
    lignes_meta[[nom]] <- resultat$ligne
  }
  ecrire_rapport_meta(lignes_meta, courbes)
  t <- do.call(rbind, lignes_meta)
  message(sprintf(
    "Méta-analyses : %s ; %.0f s",
    paste(sprintf("%s ×%.3f (I² %.0f %%)", t$polluant, t$pooled_rr, t$I2), collapse = ", "),
    as.numeric(difftime(Sys.time(), debut, units = "secs"))
  ))
  invisible(t)
}

if (sys.nframe() == 0) {
  main_meta()
}

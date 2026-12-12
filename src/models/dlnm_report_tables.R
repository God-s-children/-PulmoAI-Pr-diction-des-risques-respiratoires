# Tableaux du rapport scientifique DLNM (ticket PULMO-034).
#
# Utilisation, depuis la racine du projet : Rscript src/models/dlnm_report_tables.R
#
# Lit les résultats des tickets PULMO-029 à PULMO-032 et écrit, sans réajuster aucun modèle :
#   - models/dlnm_sensitivity_meta.csv : méta-analyse des 8 départements pour chaque variante de
#     sensibilité de PULMO-031 (metafor::rma, REML, correction de Knapp et Hartung, comme PULMO-030),
#     pour que chaque résultat de sensibilité du rapport ait son intervalle de confiance à 95 % ;
#   - docs/rapport/tables/*.tex : les tableaux LaTeX inclus par docs/rapport_dlnm.tex.
# Le rapport se compile ensuite avec pdflatex et bibtex (voir l'annexe du rapport).

NOMS_POLLUANTS <- c(pm25 = "PM\\textsubscript{2,5}", no2 = "NO\\textsubscript{2}", o3 = "O\\textsubscript{3}")
DEPARTEMENTS_NOMS <- c(
  "75" = "Paris", "77" = "Seine-et-Marne", "78" = "Yvelines", "91" = "Essonne",
  "92" = "Hauts-de-Seine", "93" = "Seine-Saint-Denis", "94" = "Val-de-Marne", "95" = "Val-d'Oise"
)
VARIANTES <- c(
  principal = "Modèle principal (spline du temps 3 ddl/an)",
  sans_covid = "Sans l'année 2021 (période Covid)",
  avec_covid = "Avec l'indicateur Covid",
  time2 = "Spline du temps 2 ddl/an",
  time4 = "Spline du temps 4 ddl/an",
  time5 = "Spline du temps 5 ddl/an",
  time6 = "Spline du temps 6 ddl/an",
  lag2 = "Retards 0 à 2 semaines",
  lag3 = "Retards 0 à 3 semaines",
  arglag2 = "Polynôme de retard de degré 2",
  pollen = "Avec le pollen (2023-W50 à 2026-W49)",
  multipolluant = "Modèle multipolluant",
  ar1 = "Avec un terme autorégressif"
)

#' Nombre au format français, avec virgule décimale.
fr <- function(x, d = 3) formatC(x, format = "f", digits = d, decimal.mark = ",")

#' Multiplicateur et intervalle à 95 % au format « 1,294 [1,231 ; 1,360] ».
avec_ic <- function(rr, bas, haut, d = 3) sprintf("%s [%s ; %s]", fr(rr, d), fr(bas, d), fr(haut, d))

#' Méta-analyse REML avec correction de Knapp et Hartung d'effets sur l'échelle logarithmique.
meta_reml <- function(yi, sei) {
  garder <- is.finite(yi) & is.finite(sei)
  if (sum(garder) < 2) stop("au moins deux estimations sont nécessaires")
  m <- metafor::rma(yi = yi[garder], sei = sei[garder], method = "REML", test = "knha",
                    control = list(maxiter = 1000, stepadj = 0.5))
  data.frame(k = m$k, rr = exp(as.numeric(m$b)), ci_lower = exp(m$ci.lb), ci_upper = exp(m$ci.ub),
             I2 = max(0, (m$QE - (m$k - 1)) / m$QE) * 100, tau2 = m$tau2)
}

#' Méta-analyse de chaque variante de sensibilité, par polluant.
meta_sensibilite <- function(sens) {
  lignes <- list()
  for (nom in names(NOMS_POLLUANTS)) {
    s <- sens[sens$polluant == nom, ]
    for (variante in names(VARIANTES)) {
      res <- meta_reml(s[[paste0("coef_", variante)]], s[[paste0("se_", variante)]])
      lignes[[length(lignes) + 1]] <- cbind(data.frame(polluant = nom, variante = variante), res)
    }
  }
  do.call(rbind, lignes)
}

#' Écrit un tableau LaTeX (booktabs) dans un fichier.
ecrire_tableau <- function(entete, lignes, colonnes, chemin) {
  contenu <- c(
    sprintf("\\begin{tabular}{%s}", colonnes), "\\toprule", paste(entete, collapse = " & "),
    "\\\\", "\\midrule", paste0(lignes, " \\\\"), "\\bottomrule", "\\end{tabular}"
  )
  con <- file(chemin, open = "wb")
  on.exit(close(con))
  writeLines(enc2utf8(contenu), con, sep = "\n", useBytes = TRUE)
  invisible(chemin)
}

#' Tableau des effets combinés (PULMO-030).
tableau_meta <- function(dossier_models, chemin) {
  lignes <- vapply(names(NOMS_POLLUANTS), function(nom) {
    m <- utils::read.csv(file.path(dossier_models, sprintf("dlnm_meta_%s.csv", nom)))
    sprintf("%s & %s & %s & %s (%d) & %s \\%%", NOMS_POLLUANTS[[nom]],
            avec_ic(m$pooled_rr, m$pooled_ci_lower, m$pooled_ci_upper),
            avec_ic(m$fe_rr, m$fe_ci_lower, m$fe_ci_upper), fr(m$Q, 2), as.integer(m$Q_df), fr(m$I2, 1))
  }, character(1))
  entete <- c("Polluant", "Effets aléatoires, IC 95\\,\\%", "Effet fixe, IC 95\\,\\%", "Q (ddl)",
              "I\\textsuperscript{2}")
  ecrire_tableau(entete, lignes, "lllrr", chemin)
}

#' Tableau des multiplicateurs cumulés par département (PULMO-029).
tableau_departements <- function(dossier_models, chemin) {
  rr <- lapply(names(NOMS_POLLUANTS), function(nom) {
    chemin_rr <- file.path(dossier_models, sprintf("dlnm_rr_%s.csv", nom))
    utils::read.csv(chemin_rr, colClasses = c(dept = "character"))
  })
  names(rr) <- names(NOMS_POLLUANTS)
  lignes <- vapply(names(DEPARTEMENTS_NOMS), function(d) {
    cellules <- vapply(names(NOMS_POLLUANTS), function(nom) {
      x <- rr[[nom]][rr[[nom]]$dept == d, ]
      avec_ic(x$cumul_rr, x$cumul_ci_lower, x$cumul_ci_upper)
    }, character(1))
    paste(c(sprintf("%s (%s)", DEPARTEMENTS_NOMS[[d]], d), cellules), collapse = " & ")
  }, character(1))
  ecrire_tableau(c("Département", paste(NOMS_POLLUANTS, "IC 95\\,\\%")), lignes, "llll", chemin)
}

#' Tableau des effets par retard (0 à 4 semaines) combinés sur les 8 départements (PULMO-029).
tableau_retards <- function(dossier_models, chemin) {
  lignes <- character(0)
  for (nom in names(NOMS_POLLUANTS)) {
    x <- utils::read.csv(file.path(dossier_models, sprintf("dlnm_rr_%s.csv", nom)))
    cellules <- vapply(0:4, function(l) {
      yi <- log(x[[sprintf("lag%d_rr", l)]])
      ecart <- log(x[[sprintf("lag%d_ci_upper", l)]]) - log(x[[sprintf("lag%d_ci_lower", l)]])
      sei <- ecart / (2 * stats::qnorm(0.975))
      res <- meta_reml(yi, sei)
      avec_ic(res$rr, res$ci_lower, res$ci_upper)
    }, character(1))
    lignes <- c(lignes, paste(c(NOMS_POLLUANTS[[nom]], cellules), collapse = " & "))
  }
  ecrire_tableau(c("Polluant", sprintf("Retard %d", 0:4)), lignes, "llllll", chemin)
}

#' Tableau des analyses de sensibilité combinées.
tableau_sensibilite <- function(meta_sens, chemin) {
  lignes <- vapply(names(VARIANTES), function(v) {
    cellules <- vapply(names(NOMS_POLLUANTS), function(nom) {
      x <- meta_sens[meta_sens$polluant == nom & meta_sens$variante == v, ]
      avec_ic(x$rr, x$ci_lower, x$ci_upper)
    }, character(1))
    paste(c(VARIANTES[[v]], cellules), collapse = " & ")
  }, character(1))
  ecrire_tableau(c("Variante", paste(NOMS_POLLUANTS, "IC 95\\,\\%")), lignes, "llll", chemin)
}

#' Tableau de sensibilité à la famille de distribution, Paris (PULMO-032).
tableau_familles <- function(dossier_models, chemin) {
  f <- utils::read.csv(file.path(dossier_models, "dlnm_alternative_families.csv"))
  z <- stats::qnorm(0.975)
  cellule <- function(coef, se) avec_ic(exp(coef), exp(coef - z * se), exp(coef + z * se))
  lignes <- vapply(seq_len(nrow(f)), function(i) {
    paste(c(NOMS_POLLUANTS[[f$polluant[i]]], cellule(f$coef_gaussien[i], f$se_gaussien[i]),
            cellule(f$coef_quasibinom[i], f$se_quasibinom[i]), cellule(f$coef_beta[i], f$se_beta[i])),
          collapse = " & ")
  }, character(1))
  ecrire_tableau(c("Polluant", "Gaussien, IC 95\\,\\%", "Quasi-binomial, IC 95\\,\\%", "Bêta, IC 95\\,\\%"),
                 lignes, "llll", chemin)
}

main_tables <- function(dossier_models = "models", dossier_tables = "docs/rapport/tables") {
  dir.create(dossier_tables, showWarnings = FALSE, recursive = TRUE)
  sens <- utils::read.csv(file.path(dossier_models, "dlnm_sensitivity.csv"))
  meta_sens <- meta_sensibilite(sens)
  utils::write.csv(meta_sens, file.path(dossier_models, "dlnm_sensitivity_meta.csv"), row.names = FALSE)
  tableau_meta(dossier_models, file.path(dossier_tables, "tab_meta.tex"))
  tableau_departements(dossier_models, file.path(dossier_tables, "tab_departements.tex"))
  tableau_retards(dossier_models, file.path(dossier_tables, "tab_retards.tex"))
  tableau_sensibilite(meta_sens, file.path(dossier_tables, "tab_sensibilite.tex"))
  tableau_familles(dossier_models, file.path(dossier_tables, "tab_familles.tex"))
  message(sprintf("%d méta-analyses de sensibilité ; 5 tableaux écrits dans %s", nrow(meta_sens), dossier_tables))
  invisible(meta_sens)
}

if (sys.nframe() == 0) {
  main_tables()
}

# Tests de src/models/dlnm_sensitivity.R (ticket PULMO-031), sur des séries simulées.
# Lancer depuis la racine : Rscript -e 'testthat::test_file("tests/test_dlnm_sensitivity.R")'
library(testthat)

racine <- normalizePath(if (file.exists("renv.lock")) "." else "..")
sources_sens <- c(
  dlnm_crossbasis.R = "build_crossbasis", dlnm_fit.R = "ajuster_dlnm", dlnm_predict.R = "predire",
  dlnm_rr.R = "ajuster_lineaire", dlnm_sensitivity.R = "ajuster_variante"
)
for (fichier in names(sources_sens)) {
  if (!exists(sources_sens[[fichier]], mode = "function")) source(file.path(racine, "src", "models", fichier))
}

DEPARTEMENTS_SENS <- c("75", "77", "78", "91", "92", "93", "94", "95")

simuler_serie_sens <- function(n = 309, graine = 1) {
  set.seed(graine)
  t <- seq_len(n)
  saison <- sin(2 * pi * t / 52.18)
  pm25 <- 9 + 3 * saison + stats::rexp(n, 0.4)
  data.frame(
    semaine = sprintf("2021-W%03d", t), time = t,
    taux_asthme = exp(7.2 + 0.3 * saison + 0.01 * pm25 + stats::rnorm(n, sd = 0.12)),
    pm25_mean = pm25, no2_mean = 15 + 5 * saison + stats::rnorm(n, sd = 3),
    o3_mean = 55 - 15 * saison + stats::rnorm(n, sd = 6), pollen_total = NA_real_,
    temperature_mean = 12 - 8 * saison + stats::rnorm(n, sd = 2),
    humidity_mean = 78 + 6 * saison + stats::rnorm(n, sd = 4),
    ira_lag0 = round(150 + 100 * pmax(saison, 0) + stats::rnorm(n, sd = 20)),
    vacances = t %% 7 == 0, ferie = t %% 11 == 0, periode_covid = t <= 52,
    week_of_year = (t - 1) %% 52 + 1, population = 2e6
  )
}

# Projet temporaire : données simulées sans pollen, multiplicateurs (PULMO-029), puis sensibilité.
projet_sens <- tempfile("projet_sens")
dir.create(file.path(projet_sens, "config"), recursive = TRUE)
dir.create(file.path(projet_sens, "data", "dlnm"), recursive = TRUE)
file.copy(file.path(racine, "config", "config.yaml"), file.path(projet_sens, "config"))
for (k in seq_along(DEPARTEMENTS_SENS)) {
  chemin <- file.path(projet_sens, "data", "dlnm", sprintf("dept_%s.csv", DEPARTEMENTS_SENS[k]))
  utils::write.csv(simuler_serie_sens(graine = k), chemin, row.names = FALSE)
}
ancien <- setwd(projet_sens)
suppressMessages(main_rr())
tableau_sens <- suppressMessages(main_sensitivity())
setwd(ancien)
cfg_sens <- lire_config(file.path(projet_sens, "config", "config.yaml"))
sens <- utils::read.csv(file.path(projet_sens, "models", "dlnm_sensitivity.csv"))

test_that("tous les modèles convergent et leur nombre correspond aux variantes", {
  # par département : 1 multipolluant + 3 polluants × (principal, 11 variantes, ar1) - pollen sans objet,
  # plus 3 polluants × 4 modèles splines (principal, df2, df3, df4)
  par_dept <- 1 + 3 * (1 + 11 + 1) - 3 + 3 * 4
  expect_equal(attr(tableau_sens, "n_modeles"), 8 * par_dept)
  donnees <- lire_departement("75", file.path(projet_sens, "data", "dlnm"))
  for (spec in variantes_lineaires(cfg_sens)[c("sans_covid", "time6", "lag2")]) {
    expect_true(ajuster_variante(donnees, "pm25", spec, cfg_sens)$modele$converged)
  }
})

test_that("aucune variante n'a un degré de retard supérieur au retard maximal", {
  for (spec in variantes_lineaires(cfg_sens)) {
    expect_lte(spec$arglag_degree, spec$lags_max)
  }
  specs <- variantes_lineaires(utils::modifyList(cfg_sens, list(arglag_degree = 4, lags_max = 4)))
  expect_equal(specs$lag2$arglag_degree, 2)
  expect_equal(specs$lag3$arglag_degree, 3)
  mauvaise <- utils::modifyList(specs$principal, list(lags_max = 2, arglag_degree = 3))
  expect_error(base_lineaire(1:50 + 0.5, mauvaise, cfg_sens), "supérieur au retard maximal")
})

test_that("le modèle multipolluant contient les trois cross-basis", {
  donnees <- lire_departement("93", file.path(projet_sens, "data", "dlnm"))
  multi <- ajuster_variante(donnees, names(POLLUANTS), variantes_lineaires(cfg_sens)$multipolluant, cfg_sens)
  noms <- names(stats::coef(multi$modele))
  for (nom in c("cb_pm25", "cb_no2", "cb_o3")) expect_true(any(startsWith(noms, paste0(nom, "v"))), info = nom)
  expect_setequal(names(multi$bases), c("cb_pm25", "cb_no2", "cb_o3"))
})

test_that("le CSV compte 24 lignes et les colonnes demandées, sans valeur manquante hors pollen", {
  expect_equal(nrow(sens), 24)
  attendues <- c("dept", "polluant", "coef_principal", "coef_sans_covid", "coef_avec_covid", "coef_time2",
                 "coef_time4", "coef_time5", "coef_time6", "coef_lag2", "coef_lag3", "coef_arglag1",
                 "coef_pollen", "coef_multipolluant", "coef_ar1", "eff_p75_principal", "eff_p75_df2", "eff_p75_df4")
  expect_true(all(attendues %in% names(sens)))
  effets <- grep("^(coef|eff_p75)_", names(sens), value = TRUE)
  expect_false(anyNA(sens[, setdiff(effets, "coef_pollen")]))
  expect_true(all(is.na(sens$coef_pollen)))  # pas de pollen dans les données simulées
})

test_that("le principal reproduit PULMO-029 et les écarts relatifs sont calculés", {
  rr <- utils::read.csv(file.path(projet_sens, "models", "dlnm_rr_pm25.csv"))
  s <- sens[sens$polluant == "pm25", ]
  expect_equal(s$coef_principal[match(rr$dept, s$dept)], rr$cumul_log, tolerance = 1e-8)
  expect_equal(sens$ecart_time4, 100 * (sens$coef_time4 - sens$coef_principal) / abs(sens$coef_principal))
  expect_equal(sens$ecart_p75_df4,
               100 * (log(sens$eff_p75_df4) - log(sens$eff_p75_principal)) / abs(log(sens$eff_p75_principal)))
  if (cfg_sens$arglag_degree == 1) expect_equal(sens$ecart_arglag1, rep(0, 24), tolerance = 1e-8)
  synthese <- synthese_variantes(sens)
  expect_true(all(c("time6", "multipolluant", "ar1", "p75_df4") %in% synthese$variante))
  expect_true(is.na(synthese$ecart_moyen[synthese$variante == "pollen"]))
})

test_that("le rapport et les graphiques de comparaison existent", {
  chemin <- file.path(projet_sens, "docs", "dlnm_sensitivity_report.md")
  expect_true(file.exists(chemin))
  rapport <- paste(readLines(chemin, encoding = "UTF-8"), collapse = "\n")
  for (motif in c("20 %", "proche de zéro", "intervalles de confiance", "Confusion saisonnière",
                  "sensibilite_dispersion.png", "sensibilite_spline_temps.png", "multipolluant")) {
    expect_true(grepl(motif, rapport, fixed = TRUE), info = motif)
  }
  figures <- file.path(projet_sens, "docs", "figures", c("sensibilite_dispersion.png", "sensibilite_spline_temps.png"))
  expect_true(all(file.exists(figures) & file.size(figures) > 5000))
  # les 16 cases de comparaison et la légende tiennent sur une seule page : la figure est haute
  # hauteur lue dans l'en-tête PNG (octets 21 à 24, entier gros-boutien)
  entete <- readBin(figures[1], "raw", n = 24)
  hauteur <- sum(as.integer(entete[21:24]) * 256^(3:0))
  expect_gte(hauteur, 2000)
})

test_that("un coefficient introuvable arrête le calcul de l'effet", {
  donnees <- lire_departement("75", file.path(projet_sens, "data", "dlnm"))
  ajuste <- ajuster_variante(donnees, "no2", variantes_lineaires(cfg_sens)$principal, cfg_sens)
  expect_error(effet_lineaire(ajuste$modele, ajuste$bases[[1]], "cb_pm25"), "coefficients absents")
})

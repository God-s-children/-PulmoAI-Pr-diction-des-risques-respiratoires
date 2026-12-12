# Tests de src/models/dlnm_crossbasis.R (ticket PULMO-026), sur des séries simulées.
# Lancer depuis la racine : Rscript -e 'testthat::test_file("tests/test_dlnm_crossbasis.R")'
library(testthat)

racine <- normalizePath(if (file.exists("renv.lock")) "." else "..")
if (!exists("build_crossbasis")) {
  # sous covr::file_coverage, les fonctions sont déjà chargées et instrumentées
  source(file.path(racine, "src", "models", "dlnm_crossbasis.R"))
}

cfg_test <- list(
  lags_max = 4, argvar_fun = "ns", argvar_df = 3, arglag_fun = "poly", arglag_degree = 2,
  time_df_per_year = 3
)

simuler <- function(n = 309, graine = 1) {
  set.seed(graine)
  t <- seq_len(n)
  saison <- sin(2 * pi * t / 52.18)
  data.frame(
    semaine = sprintf("S%03d", t), time = t,
    taux_asthme = exp(7.2 + 0.3 * saison + stats::rnorm(n, sd = 0.15)),
    pm25_mean = 9 + 3 * saison + stats::rexp(n, 0.4),
    no2_mean = 15 + 5 * saison + stats::rnorm(n, sd = 3),
    o3_mean = 55 - 15 * saison + stats::rnorm(n, sd = 6),
    pollen_total = NA_real_,
    temperature_mean = 12 - 8 * saison + stats::rnorm(n, sd = 2),
    humidity_mean = 78 + 6 * saison + stats::rnorm(n, sd = 4),
    ira_lag0 = round(150 + 100 * pmax(saison, 0) + stats::rnorm(n, sd = 20)),
    vacances = t %% 7 == 0, ferie = t %% 11 == 0, periode_covid = t <= 52,
    week_of_year = (t - 1) %% 52 + 1, population = 2e6
  )
}

test_that("build_crossbasis renvoie une cross-basis de dimension df × (degré + 1)", {
  x <- simuler()$pm25_mean
  cb <- build_crossbasis(x, cfg_test)
  expect_s3_class(cb, "crossbasis")
  expect_equal(dim(cb), c(length(x), 3 * (2 + 1)))
  expect_equal(attr(cb, "lag"), c(0, 4))
  expect_equal(sum(!stats::complete.cases(cb)), 4)  # les 4 premières semaines sans retards complets
  cb2 <- build_crossbasis(x, utils::modifyList(cfg_test, list(argvar_df = 2, arglag_degree = 1)))
  expect_equal(ncol(cb2), 2 * 2)
})

test_that("build_crossbasis refuse un degré supérieur au retard et une série non numérique", {
  x <- simuler()$no2_mean
  expect_error(build_crossbasis(x, utils::modifyList(cfg_test, list(arglag_degree = 5))), "lags_max")
  expect_error(build_crossbasis(x, utils::modifyList(cfg_test, list(argvar_df = 0))), "argvar_df")
  expect_error(build_crossbasis(as.character(x), cfg_test), "numérique")
})

test_that("la cross-basis se construit pour un autre département, sur ses propres données", {
  paris <- build_crossbasis(simuler(graine = 1)$pm25_mean, cfg_test)
  autre <- build_crossbasis(simuler(graine = 2)$pm25_mean, cfg_test)
  expect_s3_class(autre, "crossbasis")
  expect_false(isTRUE(all.equal(attr(paris, "argvar")$knots, attr(autre, "argvar")$knots)))
})

test_that("les paramètres de la configuration sont dans les plages testées", {
  cfg <- lire_config(file.path(racine, "config", "config.yaml"))
  expect_true(cfg$argvar_df %in% GRILLE_ARGVAR_DF)
  expect_true(cfg$arglag_degree %in% GRILLE_ARGLAG_DEGREE)
  expect_true(cfg$time_df_per_year %in% GRILLE_TIME_DF)
  expect_lte(cfg$arglag_degree, cfg$lags_max)
  fichier <- tempfile(fileext = ".yaml")
  writeLines(c("dlnm:", "  lags_max: 4"), fichier)
  expect_error(lire_config(fichier), "absents")
})

test_that("le modèle complet converge et respecte la limite de paramètres", {
  ajuste <- ajuster_modele(simuler(), "pm25_mean", cfg_test)
  expect_true(ajuste$modele$converged)
  expect_equal(stats::nobs(ajuste$modele), 309 - 4)
  expect_lte(nombre_parametres(ajuste$modele), PARAMETRES_MAX)
  expect_equal(ajuste$df_temps, round(3 * 309 / 52.18))
})

test_that("la grille compte 54 modèles et la règle retient la combinaison la plus simple à 2 points", {
  aic <- grille_aic(simuler(), cfg_test)
  expect_equal(nrow(aic), 54)
  expect_true(all(aic$converged))
  expect_setequal(unique(aic$polluant), c("pm25", "no2", "o3"))
  choix <- choisir_combinaison(aic)
  expect_true(choix$argvar_df %in% GRILLE_ARGVAR_DF && choix$time_df_per_year %in% GRILLE_TIME_DF)
  expect_lte(choix$somme_aic, choix$aic_minimum + TOLERANCE_AIC)

  fictif <- expand.grid(
    argvar_df = 2:3, arglag_degree = 1, time_df_per_year = 3, polluant = c("pm25", "no2", "o3")
  )
  fictif$n_params <- ifelse(fictif$argvar_df == 2, 30, 40)
  fictif$obs_par_param <- 300 / fictif$n_params
  fictif$AIC <- ifelse(fictif$argvar_df == 2, 100.5, 100)  # somme : 301,5 contre 300
  expect_equal(choisir_combinaison(fictif)$argvar_df, 2L)  # plus simple, à moins de 2 points
  fictif$AIC <- ifelse(fictif$argvar_df == 2, 110, 100)
  expect_equal(choisir_combinaison(fictif)$argvar_df, 3L)
  fictif$obs_par_param <- 5
  expect_error(choisir_combinaison(fictif), "limite")
})

test_that("ecrire_config ne modifie que les trois paramètres", {
  fichier <- tempfile(fileext = ".yaml")
  file.copy(file.path(racine, "config", "config.yaml"), fichier)
  avant <- readLines(fichier, encoding = "UTF-8")
  ecrire_config(list(argvar_df = 2L, arglag_degree = 1L, time_df_per_year = 4L), fichier)
  apres <- readLines(fichier, encoding = "UTF-8")
  expect_equal(length(apres), length(avant))
  expect_true(all(grepl("argvar_df|arglag_degree|time_df_per_year", apres[avant != apres])))
  expect_true(any(grepl("^#", apres)))  # commentaires conservés
  cfg <- lire_config(fichier)
  expect_equal(c(cfg$argvar_df, cfg$arglag_degree, cfg$time_df_per_year), c(2, 1, 4))
  writeLines("dlnm:", fichier)
  expect_error(ecrire_config(list(argvar_df = 2L), fichier), "introuvable")
})

test_that("main produit le tableau, les cross-basis, les figures, la documentation et la configuration", {
  dossier <- tempfile("projet")
  dir.create(file.path(dossier, "config"), recursive = TRUE)
  dir.create(file.path(dossier, "data", "dlnm"), recursive = TRUE)
  file.copy(file.path(racine, "config", "config.yaml"), file.path(dossier, "config"))
  utils::write.csv(simuler(), file.path(dossier, "data", "dlnm", "dept_75.csv"), row.names = FALSE)
  ancien <- setwd(dossier)
  on.exit(setwd(ancien), add = TRUE)
  choix <- suppressMessages(main())
  aic <- utils::read.csv("models/crossbasis_aic.csv")
  expect_equal(nrow(aic), 54)
  for (nom in c("pm25", "no2", "o3", "temperature")) {
    cb <- readRDS(sprintf("models/crossbasis_75_%s.rds", nom))
    expect_s3_class(cb, "crossbasis")
    expect_equal(ncol(cb), choix$argvar_df * (choix$arglag_degree + 1))
    expect_true(file.exists(sprintf("docs/figures/crossbasis_%s.png", nom)))
  }
  doc <- readLines("docs/dlnm_crossbasis_params.md", encoding = "UTF-8")
  expect_true(any(grepl("Combinaison retenue", doc)))
  expect_equal(lire_config("config/config.yaml")$argvar_df, choix$argvar_df)
  expect_error(lire_departement("13"), "introuvable")
})

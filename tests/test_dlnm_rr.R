# Tests de src/models/dlnm_rr.R (ticket PULMO-029), sur des séries simulées.
# Lancer depuis la racine : Rscript -e 'testthat::test_file("tests/test_dlnm_rr.R")'
library(testthat)

racine <- normalizePath(if (file.exists("renv.lock")) "." else "..")
for (fichier in c("dlnm_crossbasis.R", "dlnm_fit.R", "dlnm_rr.R")) {
  fonction <- c(dlnm_crossbasis.R = "build_crossbasis", dlnm_fit.R = "ajuster_dlnm",
                dlnm_rr.R = "ajuster_lineaire")[[fichier]]
  if (!exists(fonction, mode = "function")) source(file.path(racine, "src", "models", fichier))
}

DEPARTEMENTS_RR <- c("75", "77", "78", "91", "92", "93", "94", "95")

simuler_serie_rr <- function(n = 309, graine = 1) {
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

# Projet temporaire : configuration, données simulées, modèles spline (PULMO-027), puis multiplicateurs.
projet_rr <- tempfile("projet_rr")
dir.create(file.path(projet_rr, "config"), recursive = TRUE)
dir.create(file.path(projet_rr, "data", "dlnm"), recursive = TRUE)
file.copy(file.path(racine, "config", "config.yaml"), file.path(projet_rr, "config"))
for (k in seq_along(DEPARTEMENTS_RR)) {
  chemin <- file.path(projet_rr, "data", "dlnm", sprintf("dept_%s.csv", DEPARTEMENTS_RR[k]))
  utils::write.csv(simuler_serie_rr(graine = k), chemin, row.names = FALSE)
}
ancien <- setwd(projet_rr)
suppressMessages(main_fit())
tables_rr <- suppressMessages(main_rr())
setwd(ancien)
lire_rr <- function(nom) utils::read.csv(file.path(projet_rr, "models", sprintf("dlnm_rr_%s.csv", nom)))

test_that("les 3 CSV sont créés avec 8 départements et les colonnes attendues", {
  fichiers <- list.files(file.path(projet_rr, "models"), pattern = "^dlnm_rr_.*\\.csv$")
  expect_setequal(fichiers, c("dlnm_rr_pm25.csv", "dlnm_rr_no2.csv", "dlnm_rr_o3.csv"))
  attendues <- c(
    "dept", as.vector(t(outer(paste0("lag", 0:4), c("_rr", "_ci_lower", "_ci_upper"), paste0))),
    "cumul_rr", "cumul_ci_lower", "cumul_ci_upper", "cumul_log", "cumul_se", "aic_lin", "aic_spline"
  )
  for (nom in c("pm25", "no2", "o3")) {
    rr <- lire_rr(nom)
    expect_equal(nrow(rr), 8)
    expect_equal(names(rr), attendues)
    expect_setequal(as.character(rr$dept), DEPARTEMENTS_RR)
  }
})

test_that("les multiplicateurs sont strictement positifs et encadrés par leurs intervalles", {
  for (nom in c("pm25", "no2", "o3")) {
    rr <- lire_rr(nom)
    for (prefixe in c(paste0("lag", 0:4), "cumul")) {
      valeur <- rr[[paste0(prefixe, "_rr")]]
      expect_true(all(valeur > 0))
      expect_true(all(rr[[paste0(prefixe, "_ci_lower")]] < valeur))
      expect_true(all(valeur < rr[[paste0(prefixe, "_ci_upper")]]))
    }
  }
})

test_that("exp(cumul_log) vaut cumul_rr et le cumul est le produit des retards", {
  rr <- lire_rr("pm25")
  expect_equal(exp(rr$cumul_log), rr$cumul_rr, tolerance = 1e-6)
  expect_true(all(rr$cumul_se > 0))
  produit <- Reduce(`*`, lapply(paste0("lag", 0:4, "_rr"), function(colonne) rr[[colonne]]))
  expect_equal(produit, rr$cumul_rr, tolerance = 1e-6)
})

test_that("le modèle est linéaire en exposition et retrouve l'effet simulé", {
  cfg <- lire_config(file.path(projet_rr, "config", "config.yaml"))
  donnees <- lire_departement("75", file.path(projet_rr, "data", "dlnm"))
  ajuste <- ajuster_lineaire(donnees, "pm25_mean", cfg)
  expect_true(ajuste$modele$converged)
  expect_equal(attr(ajuste$cb_polluant, "argvar")$fun, "lin")
  expect_equal(ncol(ajuste$cb_polluant), cfg$arglag_degree + 1)
  # effet simulé : 0,01 par µg/m³, soit un multiplicateur cumulé de exp(0,1) pour 10 µg/m³
  rr <- lire_rr("pm25")
  expect_gt(stats::median(rr$cumul_rr), 1)
  expect_lt(abs(log(stats::median(rr$cumul_rr)) - 0.1), 0.1)
})

test_that("l'AIC spline vient des statistiques de PULMO-027, ou d'un réajustement à défaut", {
  stats_fit <- utils::read.csv(file.path(projet_rr, "models", "dlnm_fit_stats.csv"))
  rr <- lire_rr("no2")
  attendu <- stats_fit$AIC[as.character(stats_fit$dept) == "93" & stats_fit$polluant == "no2"]
  expect_equal(rr$aic_spline[as.character(rr$dept) == "93"], attendu, tolerance = 1e-9)
  cfg <- lire_config(file.path(projet_rr, "config", "config.yaml"))
  donnees <- lire_departement("93", file.path(projet_rr, "data", "dlnm"))
  expect_equal(aic_spline(donnees, "93", "no2", cfg, NULL), attendu, tolerance = 1e-6)
})

test_that("le document d'interprétation existe et contient les points demandés", {
  chemin <- file.path(projet_rr, "docs", "dlnm_rr_interpretation.md")
  expect_true(file.exists(chemin))
  doc <- paste(readLines(chemin, encoding = "UTF-8"), collapse = "\n")
  for (motif in c("multiplicateur de taux", "risque relatif strict", "1,05", "5 %", "linéaire",
                  "PULMO-028", "activité des urgences")) {
    expect_true(grepl(motif, doc, fixed = TRUE), info = motif)
  }
})

test_that("un arglag_degree supérieur à lags_max est refusé", {
  cfg <- lire_config(file.path(projet_rr, "config", "config.yaml"))
  cfg$arglag_degree <- cfg$lags_max + 1
  donnees <- lire_departement("75", file.path(projet_rr, "data", "dlnm"))
  expect_error(ajuster_lineaire(donnees, "pm25_mean", cfg), "lags_max")
})

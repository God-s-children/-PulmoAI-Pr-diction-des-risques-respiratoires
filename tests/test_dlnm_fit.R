# Tests de src/models/dlnm_fit.R (ticket PULMO-027), sur des séries simulées.
# Lancer depuis la racine : Rscript -e 'testthat::test_file("tests/test_dlnm_fit.R")'
library(testthat)

racine <- normalizePath(if (file.exists("renv.lock")) "." else "..")
if (!exists("build_crossbasis", mode = "function")) {
  source(file.path(racine, "src", "models", "dlnm_crossbasis.R"))
}
if (!exists("ajuster_dlnm", mode = "function")) {
  source(file.path(racine, "src", "models", "dlnm_fit.R"))
}

cfg_fit <- list(
  lags_max = 4, argvar_fun = "ns", argvar_df = 2, arglag_fun = "poly", arglag_degree = 1,
  time_df_per_year = 3, cen = list(pm25 = 5, no2 = 10, o3 = 60)
)

simuler_dept <- function(n = 309, graine = 1, autocorrele = FALSE, pollen_complet = FALSE) {
  set.seed(graine)
  t <- seq_len(n)
  saison <- sin(2 * pi * t / 52.18)
  bruit <- if (autocorrele) as.numeric(stats::arima.sim(list(ar = 0.85), n, sd = 0.12)) else stats::rnorm(n, sd = 0.12)
  pm25 <- 9 + 3 * saison + stats::rexp(n, 0.4)
  data.frame(
    semaine = sprintf("S%03d", t), time = t,
    taux_asthme = exp(7.2 + 0.3 * saison + 0.01 * pm25 + bruit),
    pm25_mean = pm25, no2_mean = 15 + 5 * saison + stats::rnorm(n, sd = 3),
    o3_mean = 55 - 15 * saison + stats::rnorm(n, sd = 6),
    pollen_total = if (pollen_complet) stats::rexp(n, 0.2) else c(rep(NA, 160), stats::rexp(n - 160, 0.2)),
    temperature_mean = 12 - 8 * saison + stats::rnorm(n, sd = 2),
    humidity_mean = 78 + 6 * saison + stats::rnorm(n, sd = 4),
    ira_lag0 = round(150 + 100 * pmax(saison, 0) + stats::rnorm(n, sd = 20)),
    vacances = t %% 7 == 0, ferie = t %% 11 == 0, periode_covid = t <= 52,
    week_of_year = (t - 1) %% 52 + 1, population = 2e6
  )
}

test_that("le modèle converge, contrôle les confusions et respecte la limite de paramètres", {
  ajuste <- ajuster_dlnm(simuler_dept(), "pm25_mean", cfg_fit)
  m <- ajuste$modele
  expect_true(m$converged)
  expect_equal(stats::family(m)$family, "gaussian")
  termes <- attr(stats::terms(m), "term.labels")
  expect_true(all(c("cb_polluant", "cb_temperature", "ira_lag0", "vacances", "ferie") %in% termes))
  expect_true(any(grepl("ns\\(time", termes)) && any(grepl("ns\\(humidity_mean", termes)))
  expect_false(any(grepl("periode_covid|pollen", termes)))  # pollen manquant à plus de 10 %
  expect_lte(nombre_parametres(m), PARAMETRES_MAX)
  expect_gte(stats::nobs(m) / nombre_parametres(m), OBSERVATIONS_PAR_PARAMETRE_MIN)
})

test_that("le pollen n'entre que si moins de 10 % de ses valeurs manquent", {
  expect_false(inclure_pollen(simuler_dept()))
  complet <- simuler_dept(pollen_complet = TRUE)
  expect_true(inclure_pollen(complet))
  termes <- attr(stats::terms(ajuster_dlnm(complet, "no2_mean", cfg_fit)$modele), "term.labels")
  expect_true(any(grepl("pollen_total", termes)))
})

test_that("chaque département a sa propre cross-basis", {
  a <- ajuster_dlnm(simuler_dept(graine = 1), "o3_mean", cfg_fit)
  b <- ajuster_dlnm(simuler_dept(graine = 7), "o3_mean", cfg_fit)
  expect_s3_class(a$cb_polluant, "crossbasis")
  expect_false(isTRUE(all.equal(attr(a$cb_polluant, "argvar")$knots, attr(b$cb_polluant, "argvar")$knots)))
})

test_that("les diagnostics des résidus sont calculés et la sensibilité autorégressive se déclenche", {
  propre <- traiter(simuler_dept(graine = 3), "75", "pm25", cfg_fit)$ligne
  expect_true(propre$Ljung_Box_p >= 0 && propre$Ljung_Box_p <= 1)
  expect_true(propre$Shapiro_p >= 0 && propre$Shapiro_p <= 1)
  expect_true(is.finite(propre$effet_cumule_pct) && propre$effet_cumule_bas <= propre$effet_cumule_haut)
  autocorrele <- traiter(simuler_dept(graine = 4, autocorrele = TRUE), "93", "pm25", cfg_fit)$ligne
  expect_lte(autocorrele$Ljung_Box_p, SEUIL_LJUNG_BOX)
  expect_false(is.na(autocorrele$Ljung_Box_p_ar))
  expect_gt(autocorrele$Ljung_Box_p_ar, autocorrele$Ljung_Box_p)
  d <- simuler_dept()
  r <- residus_alignes(ajuster_dlnm(d, "pm25_mean", cfg_fit)$modele, d)
  expect_length(r, nrow(d))
  expect_true(all(is.na(r[1:4])) && !anyNA(r[5:nrow(d)]))
})

test_that("main_fit écrit les 24 modèles, les statistiques, la PACF et le document de diagnostic", {
  dossier <- tempfile("projet")
  dir.create(file.path(dossier, "config"), recursive = TRUE)
  dir.create(file.path(dossier, "data", "dlnm"), recursive = TRUE)
  file.copy(file.path(racine, "config", "config.yaml"), file.path(dossier, "config"))
  departements <- c("75", "77", "78", "91", "92", "93", "94", "95")
  for (k in seq_along(departements)) {
    utils::write.csv(simuler_dept(graine = k, autocorrele = k == 2),
                     file.path(dossier, "data", "dlnm", sprintf("dept_%s.csv", departements[k])), row.names = FALSE)
  }
  ancien <- setwd(dossier)
  on.exit(setwd(ancien), add = TRUE)
  stats_df <- suppressMessages(main_fit())
  fichiers <- list.files("models", pattern = "^dlnm_dept.*\\.rds$")
  expect_length(fichiers, 24)
  expect_true(all(file.size(file.path("models", fichiers)) < 5 * 1024^2))
  modele <- readRDS("models/dlnm_dept93_no2.rds")
  expect_s3_class(modele$cb_polluant, "crossbasis")
  expect_equal(modele$departement, "93")
  lu <- utils::read.csv("models/dlnm_fit_stats.csv")
  expect_equal(nrow(lu), 24)
  attendues <- c("dept", "polluant", "n_obs", "n_params", "AIC", "BIC", "R2_ajuste", "dispersion_param",
                 "Ljung_Box_p", "Shapiro_p", "converged")
  expect_true(all(attendues %in% names(lu)))
  expect_true(all(lu$converged) && all(lu$n_obs / lu$n_params >= 6))
  expect_true(file.exists("docs/figures/dlnm_pacf_residus.png"))
  doc <- readLines("docs/dlnm_fit_diagnostics.md", encoding = "UTF-8")
  expect_true(any(grepl("Ljung et Box", doc)))
})

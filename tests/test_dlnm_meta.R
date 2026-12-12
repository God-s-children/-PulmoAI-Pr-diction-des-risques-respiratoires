# Tests de src/models/dlnm_metaanalysis.R (ticket PULMO-030), sur des séries simulées.
# Lancer depuis la racine : Rscript -e 'testthat::test_file("tests/test_dlnm_meta.R")'
library(testthat)

racine <- normalizePath(if (file.exists("renv.lock")) "." else "..")
sources_meta <- c(
  dlnm_crossbasis.R = "build_crossbasis", dlnm_fit.R = "ajuster_dlnm", dlnm_predict.R = "predire",
  dlnm_rr.R = "ajuster_lineaire", dlnm_metaanalysis.R = "meta_polluant"
)
for (fichier in names(sources_meta)) {
  if (!exists(sources_meta[[fichier]], mode = "function")) source(file.path(racine, "src", "models", fichier))
}

DEPARTEMENTS_META <- c("75", "77", "78", "91", "92", "93", "94", "95")

simuler_serie_meta <- function(n = 309, graine = 1) {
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

# Projet temporaire : données simulées, modèles splines (PULMO-027), multiplicateurs (PULMO-029), méta-analyse.
projet_meta <- tempfile("projet_meta")
dir.create(file.path(projet_meta, "config"), recursive = TRUE)
dir.create(file.path(projet_meta, "data", "dlnm"), recursive = TRUE)
file.copy(file.path(racine, "config", "config.yaml"), file.path(projet_meta, "config"))
for (k in seq_along(DEPARTEMENTS_META)) {
  chemin <- file.path(projet_meta, "data", "dlnm", sprintf("dept_%s.csv", DEPARTEMENTS_META[k]))
  utils::write.csv(simuler_serie_meta(graine = k), chemin, row.names = FALSE)
}
ancien <- setwd(projet_meta)
suppressMessages(main_fit())
suppressMessages(main_rr())
resultats_meta <- suppressMessages(main_meta())
setwd(ancien)
lire_meta <- function(nom) utils::read.csv(file.path(projet_meta, "models", sprintf("dlnm_meta_%s.csv", nom)))

test_that("les 3 CSV sont créés avec les colonnes attendues et 8 départements combinés", {
  for (nom in c("pm25", "no2", "o3")) {
    meta <- lire_meta(nom)
    expect_equal(nrow(meta), 1)
    expect_true(all(c("polluant", "pooled_rr", "pooled_ci_lower", "pooled_ci_upper", "Q", "Q_p", "I2", "tau2")
                    %in% names(meta)))
    expect_equal(meta$polluant, nom)
    expect_equal(meta$k, 8)
  }
})

test_that("l'ajustement converge et le multiplicateur combiné est encadré par son intervalle", {
  for (nom in c("pm25", "no2", "o3")) {
    meta <- lire_meta(nom)
    expect_true(meta$converged)
    expect_true(meta$pooled_ci_lower < meta$pooled_rr && meta$pooled_rr < meta$pooled_ci_upper)
    expect_true(meta$tau2 >= 0)
  }
})

test_that("Q de Cochran est calculé avec 7 degrés de liberté et une valeur p valide", {
  effets <- lire_effets("pm25", file.path(projet_meta, "models"))
  meta <- lire_meta("pm25")
  w <- 1 / effets$cumul_se^2
  moyenne_fixe <- sum(w * effets$cumul_log) / sum(w)
  expect_equal(meta$Q, sum(w * (effets$cumul_log - moyenne_fixe)^2), tolerance = 1e-6)
  expect_equal(meta$Q_df, 7)
  expect_true(meta$Q_p >= 0 && meta$Q_p <= 1)
  expect_equal(meta$fe_rr, exp(moyenne_fixe), tolerance = 1e-6)
})

test_that("I² est compris entre 0 et 100 %, borné à 0, et lu selon les seuils documentés", {
  for (nom in c("pm25", "no2", "o3")) {
    meta <- lire_meta(nom)
    expect_true(meta$I2 >= 0 && meta$I2 <= 100)
    expect_equal(meta$I2, indice_i2(meta$Q, meta$Q_df), tolerance = 1e-9)
  }
  expect_equal(indice_i2(5, 7), 0)
  expect_equal(indice_i2(14, 7), 50)
  expect_equal(indice_i2(0, 7), 0)
  expect_equal(c(lecture_i2(10), lecture_i2(40), lecture_i2(70)), c("faible", "modérée", "substantielle"))
})

test_that("les diagrammes en forêt et les courbes régionales sont créés", {
  figures <- file.path(projet_meta, "docs", "figures")
  expect_setequal(list.files(figures, pattern = "^dlnm_forest_.*\\.png$"),
                  c("dlnm_forest_pm25.png", "dlnm_forest_no2.png", "dlnm_forest_o3.png"))
  expect_setequal(list.files(figures, pattern = "^dlnm_meta_curve_.*\\.png$"),
                  c("dlnm_meta_curve_pm25.png", "dlnm_meta_curve_no2.png", "dlnm_meta_curve_o3.png"))
  expect_true(all(file.size(file.path(figures, list.files(figures, pattern = "^dlnm_(forest|meta_curve)_"))) > 5000))
})

test_that("la courbe régionale converge et ses intervalles encadrent l'effet", {
  cfg <- lire_config(file.path(projet_meta, "config", "config.yaml"))
  tous <- lire_tous_departements(DEPARTEMENTS_META, file.path(projet_meta, "data", "dlnm"))
  courbe <- courbe_regionale(DEPARTEMENTS_META, "pm25", cfg$cen[["pm25"]], tous, file.path(projet_meta, "models"))
  expect_true(courbe$converged)
  p <- courbe$prediction
  expect_length(p$predvar, NIVEAUX_COURBE)
  expect_true(all(is.finite(p$allRRfit) & p$allRRfit > 0))
  expect_true(all(p$allRRlow <= p$allRRfit & p$allRRfit <= p$allRRhigh))
  expect_length(stats::coef(courbe$meta), cfg$argvar_df)
})

test_that("le rapport existe et mentionne la non-indépendance et la faible puissance du test", {
  chemin <- file.path(projet_meta, "docs", "dlnm_meta_report.md")
  expect_true(file.exists(chemin))
  rapport <- paste(readLines(chemin, encoding = "UTF-8"), collapse = "\n")
  for (motif in c("Non-indépendance partielle", "Knapp et Hartung", "peu de puissance", "25 %", "50 %",
                  "dlnm_forest_pm25.png")) {
    expect_true(grepl(motif, rapport, fixed = TRUE), info = motif)
  }
})

test_that("un fichier de multiplicateurs manquant arrête le script avec un message clair", {
  expect_error(lire_effets("pm25", tempfile()), "introuvable")
})

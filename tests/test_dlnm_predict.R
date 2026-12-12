# Tests de src/models/dlnm_predict.R (ticket PULMO-028), sur des modèles ajustés à des séries simulées.
# Lancer depuis la racine : Rscript -e 'testthat::test_file("tests/test_dlnm_predict.R")'
library(testthat)

racine <- normalizePath(if (file.exists("renv.lock")) "." else "..")
for (fichier in c("dlnm_crossbasis.R", "dlnm_fit.R", "dlnm_predict.R")) {
  fonction <- c(dlnm_crossbasis.R = "build_crossbasis", dlnm_fit.R = "ajuster_dlnm",
                dlnm_predict.R = "predire")[[fichier]]
  if (!exists(fonction, mode = "function")) source(file.path(racine, "src", "models", fichier))
}

DEPARTEMENTS_TEST <- c("75", "77", "78", "91", "92", "93", "94", "95")

simuler_serie <- function(n = 309, graine = 1) {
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

# Projet temporaire : configuration, données simulées, 24 modèles ajustés, puis prédictions.
projet <- tempfile("projet_predict")
dir.create(file.path(projet, "config"), recursive = TRUE)
dir.create(file.path(projet, "data", "dlnm"), recursive = TRUE)
file.copy(file.path(racine, "config", "config.yaml"), file.path(projet, "config"))
for (k in seq_along(DEPARTEMENTS_TEST)) {
  chemin <- file.path(projet, "data", "dlnm", sprintf("dept_%s.csv", DEPARTEMENTS_TEST[k]))
  utils::write.csv(simuler_serie(graine = k), chemin, row.names = FALSE)
}
ancien <- setwd(projet)
suppressMessages(main_fit())
references <- suppressMessages(main_predict())
setwd(ancien)

test_that("crosspred produit un objet crosspred dont l'effet vaut 1 au niveau de référence", {
  ajuste <- readRDS(file.path(projet, "models", "dlnm_dept75_pm25.rds"))
  prediction <- predire(ajuste, references[["pm25"]])
  expect_s3_class(prediction, "crosspred")
  expect_length(prediction$predvar, NIVEAUX)
  expect_equal(colnames(prediction$matfit)[1:3], c("lag0", "lag0.2", "lag0.4"))
  cb_polluant <- ajuste$cb_polluant
  au_centre <- dlnm::crosspred(cb_polluant, ajuste$modele, cen = references[["pm25"]], at = references[["pm25"]])
  expect_equal(exp(unname(au_centre$allfit)), 1)
})

test_that("la référence est le 5e centile régional, commune aux départements, écrite dans la configuration", {
  tous <- lire_tous_departements(DEPARTEMENTS_TEST, file.path(projet, "data", "dlnm"))
  attendu <- round(unname(stats::quantile(tous$pm25_mean, 0.05)), 1)
  expect_equal(references[["pm25"]], attendu)
  cfg <- lire_config(file.path(projet, "config", "config.yaml"))
  expect_equal(unlist(cfg$cen)[c("pm25", "no2", "o3")], references[c("pm25", "no2", "o3")], tolerance = 1e-9)
  config <- readLines(file.path(projet, "config", "config.yaml"), encoding = "UTF-8")
  expect_false(any(grepl("Valeurs provisoires", config)))
  doc <- readLines(file.path(projet, "docs", "dlnm_reference.md"), encoding = "UTF-8")
  expect_true(any(grepl("5e centile régional", doc)) && any(grepl("OMS", doc)))
  expect_error(ecrire_references(references, tempfile()), "introuvable")
})

test_that("les 72 figures et les 24 fichiers de prédictions sont créés", {
  figures <- file.path(projet, "docs", "figures")
  for (famille in c("overall", "3d", "lags")) {
    expect_length(list.files(figures, pattern = sprintf("^dlnm_%s_dept.*\\.png$", famille)), 24)
  }
  csv <- list.files(file.path(projet, "models"), pattern = "^dlnm_predictions_dept.*\\.csv$")
  expect_length(csv, 24)
})

test_that("les prédictions ont les colonnes attendues et aucune valeur manquante dans les intervalles", {
  p <- utils::read.csv(file.path(projet, "models", "dlnm_predictions_dept93_no2.csv"))
  expect_true(all(c("exposition", "retard", "effet", "ci_lower", "ci_upper") %in% names(p)))
  expect_false(anyNA(p[, c("exposition", "effet", "ci_lower", "ci_upper")]))
  expect_true(all(p$ci_lower <= p$effet & p$effet <= p$ci_upper))
  expect_equal(sort(unique(p$retard[p$type == "retard"])), seq(0, 4, by = 0.2), tolerance = 1e-9)
  expect_equal(sum(p$type == "cumule_0_4"), NIVEAUX)
})

test_that("un modèle manquant arrête le script avec un message clair", {
  ancien <- setwd(projet)
  on.exit(setwd(ancien))
  file.remove("models/dlnm_dept95_o3.rds")
  expect_error(suppressMessages(main_predict()), "modèle introuvable")
})

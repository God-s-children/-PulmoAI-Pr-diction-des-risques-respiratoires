# Vérifie l'environnement R de PulmoAI (ticket PULMO-003).
# Lancer depuis la racine : Rscript -e 'testthat::test_file("tests/test_environment_r.R")'
library(testthat)

racine <- if (file.exists("renv.lock")) "." else ".."

test_that("la version de R est au moins 4.3.0", {
  expect_true(getRversion() >= "4.3.0")
})

test_that("les packages du projet se chargent", {
  for (p in c("dlnm", "mgcv", "metafor", "mixmeta", "betareg", "testthat")) {
    expect_true(requireNamespace(p, quietly = TRUE), info = p)
  }
})

test_that("crossbasis est disponible et fonctionne", {
  expect_true(is.function(dlnm::crossbasis))
  cb <- dlnm::crossbasis(seq_len(60), lag = 4,
                         argvar = list(fun = "ns", df = 3),
                         arglag = list(fun = "poly", degree = 2))
  expect_s3_class(cb, "crossbasis")
  expect_equal(ncol(cb), 9)
})

test_that("renv.lock déclare au moins 20 packages avec leur version", {
  lock <- jsonlite::read_json(file.path(racine, "renv.lock"))
  expect_gte(length(lock$Packages), 20)
  versions <- vapply(lock$Packages, function(p) p$Version, character(1))
  expect_true(all(nzchar(versions)))
})

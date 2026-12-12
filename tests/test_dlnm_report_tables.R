# Tests de src/models/dlnm_report_tables.R (ticket PULMO-034), sur des résultats simulés.
# Lancer depuis la racine : Rscript -e 'testthat::test_file("tests/test_dlnm_report_tables.R")'
library(testthat)

racine <- normalizePath(if (file.exists("renv.lock")) "." else "..")
if (!exists("meta_reml", mode = "function")) source(file.path(racine, "src", "models", "dlnm_report_tables.R"))

# Résultats simulés : 8 départements, 3 polluants, mêmes colonnes que les sorties de PULMO-029 à PULMO-032.
dossier <- tempfile("rapport")
models <- file.path(dossier, "models")
tables <- file.path(dossier, "tables")
dir.create(models, recursive = TRUE)
set.seed(34)
depts <- names(DEPARTEMENTS_NOMS)
sens <- do.call(rbind, lapply(names(NOMS_POLLUANTS), function(nom) {
  d <- data.frame(dept = depts, polluant = nom)
  for (v in names(VARIANTES)) {
    d[[paste0("coef_", v)]] <- stats::rnorm(8, 0.1, 0.02)
    d[[paste0("se_", v)]] <- stats::runif(8, 0.03, 0.06)
  }
  d
}))
utils::write.csv(sens, file.path(models, "dlnm_sensitivity.csv"), row.names = FALSE)
for (nom in names(NOMS_POLLUANTS)) {
  rr <- data.frame(dept = depts)
  for (l in 0:4) {
    est <- stats::rnorm(8, 0.02, 0.005)
    rr[[sprintf("lag%d_rr", l)]] <- exp(est)
    rr[[sprintf("lag%d_ci_lower", l)]] <- exp(est - 1.96 * 0.01)
    rr[[sprintf("lag%d_ci_upper", l)]] <- exp(est + 1.96 * 0.01)
  }
  rr$cumul_rr <- exp(sens$coef_principal[sens$polluant == nom])
  rr$cumul_ci_lower <- rr$cumul_rr * 0.9
  rr$cumul_ci_upper <- rr$cumul_rr * 1.1
  utils::write.csv(rr, file.path(models, sprintf("dlnm_rr_%s.csv", nom)), row.names = FALSE)
  utils::write.csv(data.frame(pooled_rr = 1.1, pooled_ci_lower = 1.05, pooled_ci_upper = 1.15, Q = 3.2, Q_df = 7,
                              I2 = 0, fe_rr = 1.1, fe_ci_lower = 1.06, fe_ci_upper = 1.14),
                   file.path(models, sprintf("dlnm_meta_%s.csv", nom)), row.names = FALSE)
}
utils::write.csv(data.frame(polluant = names(NOMS_POLLUANTS), coef_gaussien = 0.1, coef_quasibinom = 0.11,
                            coef_beta = 0.12, se_gaussien = 0.03, se_quasibinom = 0.03, se_beta = 0.03),
                 file.path(models, "dlnm_alternative_families.csv"), row.names = FALSE)
resultat <- suppressMessages(main_tables(models, tables))

test_that("chaque variante de sensibilité est méta-analysée, avec un intervalle qui encadre l'effet", {
  expect_equal(nrow(resultat), 3 * length(VARIANTES))
  expect_true(all(resultat$k == 8))
  expect_true(all(resultat$ci_lower < resultat$rr & resultat$rr < resultat$ci_upper))
  expect_true(all(resultat$I2 >= 0 & resultat$I2 <= 100))
  expect_true(file.exists(file.path(models, "dlnm_sensitivity_meta.csv")))
})

test_that("la méta-analyse REML avec Knapp et Hartung reproduit l'effet fixe quand tau² est nul", {
  yi <- c(0.10, 0.11, 0.09, 0.10)
  sei <- c(0.05, 0.05, 0.05, 0.05)
  res <- meta_reml(yi, sei)
  expect_equal(log(res$rr), mean(yi), tolerance = 1e-6)
  expect_equal(res$tau2, 0)
  expect_error(meta_reml(0.1, 0.05), "au moins deux")
})

test_that("les 5 tableaux LaTeX sont écrits, avec un intervalle à 95 % dans chaque cellule d'effet", {
  fichiers <- c("tab_meta.tex", "tab_departements.tex", "tab_retards.tex", "tab_sensibilite.tex", "tab_familles.tex")
  expect_true(all(file.exists(file.path(tables, fichiers))))
  dep <- readLines(file.path(tables, "tab_departements.tex"), encoding = "UTF-8")
  lignes <- grep(" & .*\\\\\\\\$", dep, value = TRUE)
  lignes <- lignes[!grepl("Département", lignes)]
  expect_length(lignes, 8)
  expect_true(all(lengths(regmatches(lignes, gregexpr("\\[[0-9,]+ ; [0-9,]+\\]", lignes))) == 3))
  sensib <- readLines(file.path(tables, "tab_sensibilite.tex"), encoding = "UTF-8")
  expect_true(any(grepl("multipolluant", sensib)))
})

test_that("les nombres sont écrits avec une virgule décimale", {
  expect_equal(fr(1.2345), "1,234")
  expect_equal(avec_ic(1.1, 1.0, 1.2, d = 2), "1,10 [1,00 ; 1,20]")
})

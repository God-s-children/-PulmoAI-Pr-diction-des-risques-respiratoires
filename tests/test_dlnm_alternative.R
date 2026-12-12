# Tests de src/models/dlnm_alternative_families.R (ticket PULMO-032), sur une série simulée.
# Lancer depuis la racine : Rscript -e 'testthat::test_file("tests/test_dlnm_alternative.R")'
library(testthat)

racine <- normalizePath(if (file.exists("renv.lock")) "." else "..")
sources_familles <- c(dlnm_crossbasis.R = "build_crossbasis", dlnm_fit.R = "ajuster_dlnm",
                      dlnm_alternative_families.R = "ajuster_famille")
for (fichier in names(sources_familles)) {
  if (!exists(sources_familles[[fichier]], mode = "function")) source(file.path(racine, "src", "models", fichier))
}

simuler_serie_famille <- function(n = 309, graine = 75) {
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

# Projet temporaire : configuration et série simulée du département 75, puis comparaison des familles.
projet_fam <- tempfile("projet_familles")
dir.create(file.path(projet_fam, "config"), recursive = TRUE)
dir.create(file.path(projet_fam, "data", "dlnm"), recursive = TRUE)
file.copy(file.path(racine, "config", "config.yaml"), file.path(projet_fam, "config"))
utils::write.csv(simuler_serie_famille(), file.path(projet_fam, "data", "dlnm", "dept_75.csv"), row.names = FALSE)
ancien <- setwd(projet_fam)
tableau_fam <- suppressMessages(main_familles())
setwd(ancien)
cfg_fam <- lire_config(file.path(projet_fam, "config", "config.yaml"))
donnees_fam <- lire_departement("75", file.path(projet_fam, "data", "dlnm"))

test_that("les 3 modèles quasi-binomiaux et les 3 modèles bêta convergent", {
  for (nom in names(POLLUANTS)) {
    quasi <- ajuster_famille(donnees_fam, POLLUANTS[[nom]], cfg_fam, "quasibinom")
    expect_true(quasi$modele$converged, info = nom)
    expect_equal(stats::family(quasi$modele)$family, "quasibinomial")
    beta <- ajuster_famille(donnees_fam, POLLUANTS[[nom]], cfg_fam, "beta")
    expect_true(beta$modele$converged, info = nom)
    expect_s3_class(beta$modele, "betareg")
    expect_true(all(beta$modele$y > 0 & beta$modele$y < 1))
  }
  expect_true(all(tableau_fam$converged))
  expect_error(ajuster_famille(donnees_fam, "pm25_mean", cfg_fam, "poisson"), "famille inconnue")
})

test_that("le CSV est créé avec 3 polluants et les colonnes demandées", {
  csv <- utils::read.csv(file.path(projet_fam, "models", "dlnm_alternative_families.csv"))
  expect_equal(nrow(csv), 3)
  expect_equal(csv$polluant, c("pm25", "no2", "o3"))
  expect_true(all(c("polluant", "coef_gaussien", "coef_quasibinom", "coef_beta", "ecart_relatif_pct")
                  %in% names(csv)))
})

test_that("tous les coefficients sont des nombres finis et les écarts sont cohérents", {
  csv <- utils::read.csv(file.path(projet_fam, "models", "dlnm_alternative_families.csv"))
  coefs <- unlist(csv[, c("coef_gaussien", "coef_quasibinom", "coef_beta", "se_gaussien", "se_quasibinom", "se_beta")])
  expect_true(all(is.finite(coefs)))
  expect_true(all(csv[, c("se_gaussien", "se_quasibinom", "se_beta")] > 0))
  expect_equal(csv$ecart_beta_pct, 100 * (csv$coef_beta - csv$coef_gaussien) / abs(csv$coef_gaussien))
  expect_equal(csv$ecart_relatif_pct, pmax(abs(csv$ecart_quasibinom_pct), abs(csv$ecart_beta_pct)))
  # proportion petite : logit et logarithme varient presque pareil, l'effet simulé de PM2.5 garde son signe
  pm25 <- csv[csv$polluant == "pm25", ]
  expect_true(sign(pm25$coef_quasibinom) == sign(pm25$coef_gaussien))
  expect_true(sign(pm25$coef_beta) == sign(pm25$coef_gaussien))
})

test_that("le document est créé, compte au moins 50 lignes et contient les points demandés", {
  chemin <- file.path(projet_fam, "docs", "dlnm_alternative_families.md")
  expect_true(file.exists(chemin))
  lignes <- readLines(chemin, encoding = "UTF-8")
  expect_gte(length(lignes), 50)
  doc <- paste(lignes, collapse = "\n")
  for (motif in c("quasibinomial()", "betareg::betareg", "multiplicateur de taux", "rapport de cotes",
                  "changement de proportion", "approximatif", "transformation plus", "produit minimal viable",
                  "analyse de sensibilité")) {
    expect_true(grepl(motif, doc, fixed = TRUE), info = motif)
  }
})

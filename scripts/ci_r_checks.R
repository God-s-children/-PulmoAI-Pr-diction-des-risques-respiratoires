# Contrôles R de l'intégration continue (ticket PULMO-004).
# Utilisation, depuis la racine du projet : Rscript scripts/ci_r_checks.R
# 1. style du code R de src/ avec lintr (0 erreur attendue)
# 2. tests testthat du dossier tests/
# 3. couverture des scripts R de src/ avec covr (au moins 50 % au jalon M0)

SEUIL_COUVERTURE <- 50

# 1. Style
lints <- lintr::lint_dir("src")
print(lints)
erreurs <- Filter(function(l) l$type == "error", lints)
if (length(erreurs) > 0) stop(length(erreurs), " erreur(s) lintr dans src/.")
message("lintr : ", length(lints), " remarque(s), 0 erreur.")

# 2. Tests
resultats <- testthat::test_dir("tests", reporter = "summary", stop_on_failure = TRUE)

# 3. Couverture des scripts R de src/
sources <- list.files("src", pattern = "\\.[rR]$", recursive = TRUE, full.names = TRUE)
tests_r <- list.files("tests", pattern = "^test.*\\.[rR]$", full.names = TRUE)
if (length(sources) == 0) {
  message("covr : aucun script R dans src/ pour l'instant, couverture non calculée.")
} else {
  couverture <- covr::file_coverage(sources, tests_r)
  print(couverture)
  pourcentage <- covr::percent_coverage(couverture)
  message(sprintf("covr : couverture des scripts R = %.1f %%", pourcentage))
  if (pourcentage < SEUIL_COUVERTURE) {
    stop(sprintf("Couverture R inférieure à %d %%.", SEUIL_COUVERTURE))
  }
}

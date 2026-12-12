# Configure l'environnement R de PulmoAI avec renv (ticket PULMO-003).
# Utilisation, depuis la racine du projet :  Rscript scripts/setup_r_env.R
# - premier poste : initialise renv, installe les packages et crée renv.lock
# - autres postes : si renv.lock existe déjà, restaure simplement l'environnement

packages <- c(
  "dlnm",      # modèles à retards distribués non linéaires
  "mgcv",      # splines de lissage
  "metafor",   # méta-analyse
  "mixmeta",   # méta-analyse multivariée des courbes DLNM
  "betareg",   # régression bêta (sensibilité à la famille, PULMO-032)
  "testthat",  # tests unitaires
  "lintr",     # contrôle de style (intégration continue)
  "covr"       # couverture des tests (intégration continue)
)

if (getRversion() < "4.3.0") {
  stop("R 4.3.0 ou supérieur est requis (version trouvée : ", getRversion(), ").")
}
message("R ", getRversion(), " détecté.")

options(repos = c(CRAN = "https://cloud.r-project.org"))
if (!requireNamespace("renv", quietly = TRUE)) {
  # Bibliothèque personnelle : la bibliothèque système (Program Files) n'est
  # pas accessible en écriture, et Rscript ne crée pas ce dossier tout seul.
  lib_user <- Sys.getenv("R_LIBS_USER")
  dir.create(lib_user, recursive = TRUE, showWarnings = FALSE)
  .libPaths(c(lib_user, .libPaths()))
  install.packages("renv", lib = lib_user)
}

if (file.exists("renv.lock") && dir.exists("renv")) {
  message("renv.lock trouvé : restauration de l'environnement.")
  source("renv/activate.R")
  renv::restore(prompt = FALSE)
} else {
  message("Initialisation de renv et installation des packages.")
  renv::init(bare = TRUE, restart = FALSE)
  # Tous les packages installés sont déclarés : le code R ne les appelle pas
  # encore tous par library(), ce qui ferait signaler un projet désynchronisé.
  renv::settings$snapshot.type("all")
  renv::install(packages, prompt = FALSE)
  renv::snapshot(prompt = FALSE)
}
for (d in c("local", "staging")) dir.create(file.path("renv", d), showWarnings = FALSE)

# Vérifications
library(dlnm)
stopifnot(is.function(dlnm::crossbasis))
lock <- jsonlite::read_json("renv.lock")
n <- length(lock$Packages)
message(n, " packages déclarés dans renv.lock.")
if (n < 20) warning("Moins de 20 packages dans renv.lock.")
message("Environnement R prêt.")

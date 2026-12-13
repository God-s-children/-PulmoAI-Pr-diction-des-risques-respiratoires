# Hébergement gratuit

PulmoAI n'a pas de budget. L'application est une application Streamlit : elle sera publiée sur Streamlit Community Cloud, qui la lance depuis le dépôt GitHub, fournit une adresse en `.streamlit.app` et le HTTPS. Il n'y a pas de serveur à administrer, pas de base distante et pas de service payant.

La mise en ligne elle-même est le ticket PULMO-065. Ce document décrit le choix, les limites et ce que le dépôt doit contenir pour que le service puisse démarrer.

## Streamlit Community Cloud

- Le fichier lancé est `src/frontend/app.py`.
- La version de Python est 3.11.
- Le fichier de dépendances est `requirements-app.txt` (au plus 15 paquets épinglés), pas `requirements.txt`, qui contient aussi l'ingestion, R n'est pas concerné, et les outils de test.
- L'application lit ses modèles, sa base et ses contours dans `artifacts/`. `scripts/build_artifacts.py` recopie ces fichiers depuis `models/` et `data/`, refuse un fichier de plus de 50 Mo et un ensemble de plus de 200 Mo. Le dernier assemblage pèse 7,81 Mo.
- `.streamlit/config.toml` à la racine porte le thème (`primaryColor` = `#0066CC`) et `headless = true`. Le service ne lit pas un fichier de configuration placé ailleurs. Les secrets restent dans `.streamlit/secrets.toml`, ignoré par Git.

## Limites de l'offre gratuite

- Mémoire d'environ 1 Go par application. La valeur affichée a varié selon les comptes, jusqu'à 2,7 Go. Le budget visé pour PulmoAI après l'ouverture des quatre pages est inférieur à 800 Mo (`docs/deploy/budget_memoire.md`).
- Mise en veille après une période sans visite, puis redémarrage en quelques dizaines de secondes. Ce délai est acceptable pour un outil de recherche.
- Une seule application privée. Les applications publiques ne sont pas limitées en nombre sur cette offre. Tant que le dépôt est privé, PulmoAI occupe cette place unique.
- Absence de domaine personnalisé. L'adresse est en `.streamlit.app`.
- Serveurs situés aux États-Unis.

## Pourquoi pas un serveur payant

Le projet ne peut pas payer un serveur, un nom de domaine ni une base hébergée. Un serveur payant demanderait aussi d'administrer le système, les certificats et les mises à jour. Streamlit Community Cloud reprend le même `streamlit run` que le développement local, à partir du dépôt, sans cette charge.

## Autres options gratuites étudiées

- **Hugging Face Spaces**, avec un Space Streamlit sur CPU gratuit. L'application y tournerait, avec une mise en veille comparable. Le dépôt, les revues et le futur déploiement par GitHub Actions sont déjà sur GitHub : publier une seconde copie du code éloigne les artefacts du dépôt qui les versionne.
- **GitHub Pages**. Le service ne sert que des fichiers statiques. Il ne lance pas Python, DuckDB ni XGBoost.
- **Un espace gratuit d'exécution à la demande** (par exemple un conteneur qui s'éteint). Il faudrait y réécrire le démarrage et y transporter `artifacts/` à part. Community Cloud fait déjà ce démarrage pour une application Streamlit.

Streamlit Community Cloud est retenu parce que l'application est déjà Streamlit, que les fichiers nécessaires tiennent dans le dépôt, et que l'offre couvre l'adresse et le HTTPS sans dépense.

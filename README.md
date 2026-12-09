# -PulmoAI-Pr-diction-des-risques-respiratoires
Domaine : Santé publique, épidémiologie, environnement, IA.

Le problème

Les maladies respiratoires constituent un enjeu majeur de santé publique.

L'asthme, les maladies pulmonaires chroniques et d'autres affections respiratoires peuvent être influencés ou aggravés par plusieurs facteurs environnementaux.

Parmi ces facteurs :

Pollution atmosphérique.

Particules fines PM2.5 et PM10.

Dioxyde d'azote.

Pollen.

Température.

Humidité.

Conditions météorologiques.

Les données environnementales et sanitaires sont souvent issues de systèmes différents.

Il existe donc un intérêt scientifique à mieux comprendre les relations entre exposition environnementale et évolution des indicateurs de santé respiratoire.

La solution envisagée

Développer une plateforme d'analyse prédictive qui croise les données environnementales et les données sanitaires agrégées pour étudier les variations des risques respiratoires dans le temps et dans l'espace.

PulmoAI devra :

Collecter les données environnementales.

Intégrer des données épidémiologiques agrégées.

Analyser les corrélations entre pollution et indicateurs respiratoires.

Étudier les effets différés de certaines expositions.

Identifier les périodes et territoires présentant des tendances préoccupantes.

Produire des cartes de risque et des indicateurs de surveillance.

Fournir des informations utiles aux organismes de santé publique.

Intelligence artificielle

Explorer :

XGBoost.

LightGBM.

Random Forest.

Modèles spatio-temporels.

Séries temporelles.

Analyse de corrélation et modèles statistiques.

Modèles explicables avec SHAP.

Une attention particulière devra être portée à la distinction entre corrélation et causalité.

Sources de données à explorer

Santé publique France.

Atmo France.

Copernicus CAMS.

Données météorologiques.

Données épidémiologiques publiques.

Données de recherche scientifique.

MVP envisagé

Une plateforme permettant :

De sélectionner une région.

De visualiser les niveaux de pollution.

De consulter les indicateurs sanitaires disponibles.

D'étudier les relations entre exposition et santé.

De visualiser les évolutions dans le temps.

De produire des estimations de risques territoriaux avec leurs incertitudes.

Indicateurs de réussite

Qualité des modèles prédictifs.

Robustesse des résultats sur différentes régions.

Qualité des données sanitaires.

Capacité de généralisation.

Interprétabilité des résultats.

Vision à long terme : Développer une solution d'aide à la surveillance et à la prévention des risques respiratoires, destinée aux organismes de santé publique, aux chercheurs et aux collectivités.

Limite importante : PulmoAI ne sera pas un outil de diagnostic individuel. Les résultats devront être validés scientifiquement et ne remplaceront jamais une consultation médicale.


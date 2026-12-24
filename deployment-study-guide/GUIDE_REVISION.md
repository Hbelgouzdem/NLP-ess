# DevOps & MLOps — The Complete Study Guide

Guide de révision de DocuFlow AI. Chaque fiche relie le concept à une décision ou à un résultat vérifié dans le dépôt.

## État du projet

Ruff, Pytest, Playwright, Vitest, SonarQube, k6, MLflow, RAGAS et Docker Compose sont vérifiés localement. GitHub Actions a été contrôlé au niveau de sa configuration. Black, pre-commit, le Model Registry et le déploiement automatique sont des évolutions proposées.

## Module 01 — Git et GitHub

Versionner et collaborer.

### Git et le dépôt

**Définition**

Git enregistre l’historique des fichiers dans des commits. Un dépôt comprend les fichiers suivis et leur historique. GitHub héberge des dépôts distants et facilite la collaboration.

**Pourquoi ?**

Retrouver une version, comprendre un changement et relire le travail avant intégration.

**Comment ?**

Inspecter les changements → sélectionner les fichiers → créer un commit → envoyer la branche si un distant est configuré.

**Dans notre projet**

Le dossier analysé contient le workflow destiné à GitHub. La validation disponible est locale.

**Exemple de code**

```
git status
git add deployment-study-guide/
git commit -m "Ajouter le guide de révision"
```

**À retenir**

Un commit fixe un état local. Un push transfère les commits vers un dépôt distant.

**Question du professeur**

Qu’est-ce qu’un dépôt Git ?

Un ensemble de fichiers suivis et leur historique versionné.

### Branches et pull requests

**Définition**

Une branche est une référence mobile vers un commit. Une pull request propose l’intégration d’une branche dans une autre.

**Pourquoi ?**

Isoler un changement et permettre une relecture avec des vérifications automatiques.

**Comment ?**

Créer une branche → committer → pousser → ouvrir la PR → examiner les contrôles → fusionner.

**Dans notre projet**

La configuration prévoit des contrôles sur les PR et sur les pushs vers main, master et les tags v*.

**Exemple de code**

```
git switch -c feature/guide
git push -u origin feature/guide
```

**À retenir**

Une PR est une proposition de fusion accompagnée d’une discussion.

**Question du professeur**

Comment expliquer « Branches et pull requests » en une phrase ?

Une PR est une proposition de fusion accompagnée d’une discussion.

### Versions et tags

**Définition**

Un tag désigne un commit précis. Le versionnage sémantique exprime une version majeure, mineure et corrective.

**Pourquoi ?**

Associer un livrable à un état identifiable du code.

**Comment ?**

Choisir un commit validé → créer un tag → pousser le tag → relever le digest de l’image construite.

**Dans notre projet**

Le motif v* peut lancer le workflow. La construction peut étiqueter les images avec la référence ou le SHA.

**Exemple de code**

```
git tag -a v1.2.0 -m "Version 1.2.0"
git push origin v1.2.0
```

**À retenir**

Un tag facilite la lecture humaine. Le digest identifie le contenu exact d’une image.

**Question du professeur**

Comment expliquer « Versions et tags » en une phrase ?

Un tag facilite la lecture humaine. Le digest identifie le contenu exact d’une image.

## Module 02 — GitHub Actions et CI/CD

Automatiser du push à l’image.

### CI, livraison et déploiement

**Définition**

L’intégration continue vérifie les changements. La livraison continue garde une version publiable. Le déploiement continu met automatiquement une version validée en service.

**Pourquoi ?**

Réduire les erreurs manuelles et répéter les contrôles avec le même environnement.

**Comment ?**

Déclencher un workflow → vérifier le code → construire → publier → déployer si une étape cible est définie.

**Dans notre projet**

Le workflow prévoit la construction et la publication GHCR. Le démarrage de la pile est documenté avec Docker Compose.

**À retenir**

GHCR distribue les images. Un déploiement utilise ces images sur un environnement cible.

**Question du professeur**

Que fait une PR ?

Elle propose une fusion, permet la relecture et déclenche les contrôles prévus.

### Workflow, jobs, steps et runner

**Définition**

Un workflow YAML décrit quand exécuter des jobs. Un runner exécute les steps de chaque job.

**Pourquoi ?**

Rendre visibles les dépendances, les commandes et les causes d’échec.

**Comment ?**

Lire on → repérer runs-on → suivre steps et needs → consulter les logs et artefacts.

**Dans notre projet**

Les jobs quality et containers utilisent Ubuntu. containers attend le succès de quality. La matrice construit api et web.

**Exemple de code**

```
jobs:
  containers:
    needs: quality
    runs-on: ubuntu-latest
```

**À retenir**

Un test en échec bloque le job dépendant. Une étape always() peut encore publier des rapports.

**Question du professeur**

Comment expliquer « Workflow, jobs, steps et runner » en une phrase ?

Un test en échec bloque le job dépendant. Une étape always() peut encore publier des rapports.

### Déclencheurs et secrets

**Définition**

Un événement déclenche le workflow. Une variable configure un comportement et un secret conserve une valeur sensible.

**Pourquoi ?**

Activer les bons contrôles selon le contexte et protéger les jetons.

**Comment ?**

Identifier push, pull_request et workflow_dispatch → limiter les permissions → injecter les secrets uniquement dans les étapes utiles.

**Dans notre projet**

SonarQube dépend de DOCUFLOW_SONAR_ENABLED et des secrets SONAR_HOST_URL et SONAR_TOKEN, hors PR. La publication GHCR est aussi exclue des PR.

**À retenir**

Un secret se transmet par configuration sécurisée. Éviter son affichage dans les logs.

**Question du professeur**

Comment expliquer « Déclencheurs et secrets » en une phrase ?

Un secret se transmet par configuration sécurisée. Éviter son affichage dans les logs.

## Module 03 — Qualité du code

Lire, corriger, formater.

### Ruff

**Définition**

Ruff inspecte le code Python et fournit un formateur. Le lint cherche des motifs problématiques, comme un import inutilisé.

**Pourquoi ?**

Détecter des défauts sans exécuter l’application et uniformiser le style.

**Comment ?**

Lire la configuration → lancer le lint → examiner les constats → vérifier le format.

**Dans notre projet**

Le job quality exécute Ruff en JSON et ruff format --check. Les règles sont dans backend/pyproject.toml.

**Exemple de code**

```
python -m ruff check backend
python -m ruff format backend --check
```

**À retenir**

Le lint et le formatage sont deux contrôles distincts.

**Question du professeur**

À quoi sert Ruff ?

À analyser le code Python et, avec son formateur, à uniformiser son style.

### Black et pre-commit

**Définition**

Black formate le code Python. Pre-commit exécute des hooks associés aux étapes de Git, souvent avant un commit.

**Pourquoi ?**

Gagner du temps en détectant localement les écarts avant la CI.

**Comment ?**

Choisir un formateur → déclarer des hooks → installer les hooks → vérifier leurs versions en CI.

**Dans notre projet**

L’audit a trouvé le formateur Ruff dans le workflow. Black et pre-commit sont présentés comme options.

**Exemple de code**

```
python -m black --check backend
```

**À retenir**

Avec deux formateurs, des règles divergentes peuvent faire osciller les fichiers. Choisir une convention.

**Question du professeur**

Comment expliquer « Black et pre-commit » en une phrase ?

Avec deux formateurs, des règles divergentes peuvent faire osciller les fichiers. Choisir une convention.

### SonarQube

**Définition**

SonarQube analyse le code et rassemble métriques, constats et conditions de Quality Gate.

**Pourquoi ?**

Suivre l’évolution des défauts et rendre les conditions de validation visibles.

**Comment ?**

Produire la couverture → scanner le code → importer les rapports → consulter la décision et les constats.

**Dans notre projet**

sonar-project.properties référence le XML de couverture et le rapport pytest. Le rapport local enregistré indique OK et zéro constat ouvert.

**À retenir**

Le Quality Gate résume un ensemble de conditions mesurées.

**Question du professeur**

Comment expliquer « SonarQube » en une phrase ?

Le Quality Gate résume un ensemble de conditions mesurées.

## Module 04 — Tests logiciels

Vérifier le comportement.

### Pytest et tests unitaires

**Définition**

Pytest découvre et exécute des tests Python. Un test unitaire vérifie une règle ou un composant étroitement isolé.

**Pourquoi ?**

Obtenir une réponse rapide lorsqu’une règle métier change.

**Comment ?**

Préparer les entrées → appeler la fonction → vérifier la sortie → couvrir un cas limite.

**Dans notre projet**

Les suites couvrent notamment le traitement des documents, les workflows, la qualité et la recherche vectorielle.

**Exemple de code**

```
python -m pytest -c backend/pytest.ini -q
```

**À retenir**

Un bon test de régression reproduit un problème concret avec une assertion stable.

**Question du professeur**

Que prouve un E2E ?

Qu’un parcours défini fonctionne à travers les composants utilisés dans le scénario.

### Intégration, API et E2E

**Définition**

Un test d’intégration vérifie la collaboration de composants. Un test fonctionnel vérifie un comportement attendu. Un E2E suit un parcours à travers le système.

**Pourquoi ?**

Couvrir les risques de raccordement et les parcours réellement utilisés.

**Comment ?**

Pour une API, appeler une route avec ses données et vérifier statut et contenu. Pour un E2E, reproduire les actions dans un navigateur.

**Dans notre projet**

Le backend teste l’API et le traitement. Playwright vérifie le parcours navigateur, et Vitest couvre des comportements frontend.

**Exemple de code**

```
npm --prefix frontend run test:e2e
```

**À retenir**

Plus le périmètre du test est large, plus le diagnostic d’un échec peut demander du contexte.

**Question du professeur**

Comment expliquer « Intégration, API et E2E » en une phrase ?

Plus le périmètre du test est large, plus le diagnostic d’un échec peut demander du contexte.

### Couverture et k6

**Définition**

La couverture rapporte des lignes ou branches exécutées. k6 mesure le comportement sous une charge définie.

**Pourquoi ?**

Repérer les zones peu testées et vérifier des seuils de latence ou d’erreurs.

**Comment ?**

Lire le XML de couverture → repérer une branche manquante → exécuter une charge → comparer p95 et taux d’erreur avec le même profil.

**Dans notre projet**

Le XML Python mesure 73,81 % des lignes. Le rapport k6 Compose indique 409 requêtes, zéro erreur HTTP et un p95 d’environ 169 ms sur huit secondes.

**Exemple de code**

```
docker compose run --rm k6
```

**À retenir**

p95 signifie que 95 % des durées observées se situent au plus à cette valeur. Le profil de charge donne le contexte.

**Question du professeur**

Comment expliquer « Couverture et k6 » en une phrase ?

p95 signifie que 95 % des durées observées se situent au plus à cette valeur. Le profil de charge donne le contexte.

## Module 05 — MLflow et MLOps

Comparer avec des preuves.

### MLOps et Tracking

**Définition**

Le MLOps applique des pratiques d’ingénierie au cycle de vie des modèles. MLflow Tracking journalise les expérimentations.

**Pourquoi ?**

Relier un résultat à une version, des paramètres, des données et un environnement.

**Comment ?**

Créer une expérience → ouvrir un run → journaliser métriques et paramètres → joindre les artefacts → comparer.

**Dans notre projet**

Le module tracking de DocuFlow lit les rapports produits et les journalise. Le serveur Compose et le stockage natif sont documentés.

**Exemple de code**

```
python -m app.evaluation.tracking benchmark
```

**À retenir**

Une expérience regroupe des runs. Un run documente une exécution.

**Question du professeur**

Qu’est-ce qu’un run MLflow ?

Une exécution accompagnée de paramètres, métriques et fichiers.

### Paramètres, métriques et artefacts

**Définition**

Un paramètre décrit une entrée. Une métrique est une mesure. Un artefact est un fichier associé au run.

**Pourquoi ?**

Comparer les méthodes et retrouver les preuves derrière un tableau de résultats.

**Comment ?**

Fixer le corpus et le protocole → enregistrer le fournisseur et sa configuration → comparer des mesures comparables → consulter les rapports.

**Dans notre projet**

Les comparaisons du benchmark OCR/IA et le rapport RAGAS sont journalisables. Onze exécutions étaient visibles sous Compose lors de la validation.

**À retenir**

Comparer deux chiffres sans leurs conditions de mesure peut conduire à une mauvaise décision.

**Question du professeur**

Comment expliquer « Paramètres, métriques et artefacts » en une phrase ?

Comparer deux chiffres sans leurs conditions de mesure peut conduire à une mauvaise décision.

### Model Registry et versions

**Définition**

Un registre organise des modèles nommés, leurs versions et leurs références. Il facilite la sélection d’un candidat à promouvoir.

**Pourquoi ?**

Retrouver un modèle précis et associer sa promotion à des preuves.

**Comment ?**

Enregistrer un modèle candidat → consulter son run → attribuer une référence de déploiement → valider la version sélectionnée.

**Dans notre projet**

Le Tracking est vérifié. La promotion via Model Registry est une évolution proposée. Le projet utilise actuellement des modèles Ollama configurés par identifiant.

**À retenir**

Tracking documente une expérience. Un registre organise les versions de modèles sélectionnées.

**Question du professeur**

Comment expliquer « Model Registry et versions » en une phrase ?

Tracking documente une expérience. Un registre organise les versions de modèles sélectionnées.

## Module 06 — RAGAS et évaluation du RAG

Relier réponses, preuves et mesures.

### RAG, ChromaDB et Ollama

**Définition**

Un RAG récupère des passages pertinents avant de générer une réponse avec le contexte fourni.

**Pourquoi ?**

Ancrer la réponse dans les documents et fournir des citations vérifiables.

**Comment ?**

Extraire le texte → découper → indexer → filtrer les droits → récupérer les passages → générer → vérifier les citations.

**Dans notre projet**

LangChain et ChromaDB participent à la recherche hybride. BGE-M3 calcule les embeddings et Qwen 2.5 1.5B via Ollama produit les réponses.

**À retenir**

Le document cité doit être accessible et le passage cité doit soutenir la réponse.

**Question du professeur**

Que mesure Faithfulness ?

Le niveau d’appui des affirmations de la réponse sur le contexte fourni.

### Quatre métriques RAGAS

**Définition**

Faithfulness mesure l’appui des affirmations sur le contexte fourni. Answer Relevancy estime la pertinence de la réponse pour la question. Context Precision examine le classement des passages utiles. Context Recall estime si le contexte contient les informations nécessaires à la réponse de référence.

**Pourquoi ?**

Identifier si le défaut vient de la génération, des passages récupérés ou des deux.

**Comment ?**

Fixer une question et une référence → comparer le contexte récupéré et la réponse → exécuter les quatre métriques → examiner les cas faibles.

**Dans notre projet**

Sur une question synthétique, le rapport indique 1,00 en fidélité, 0,834 en pertinence, environ 1,00 en précision du contexte et 1,00 en rappel. Qwen a généré et jugé la réponse.

**Exemple de code**

```
python -m app.evaluation.ragas_eval --limit 1
```

**À retenir**

Une bonne fidélité peut coexister avec un faible rappel si la réponse est prudente et si plusieurs informations manquent.

**Question du professeur**

Comment expliquer « Quatre métriques RAGAS » en une phrase ?

Une bonne fidélité peut coexister avec un faible rappel si la réponse est prudente et si plusieurs informations manquent.

### Protocole d’évaluation

**Définition**

Une évaluation compare des résultats selon un protocole qui précise le corpus, les références, le juge et la version.

**Pourquoi ?**

Mesurer la qualité et les régressions avec des résultats comparables.

**Comment ?**

Élargir le corpus → établir des références contrôlées → inclure des cas négatifs → répéter et journaliser les résultats.

**Dans notre projet**

Le test local est une preuve de fonctionnement sur un exemple. Passer un autre juge local avec --judge et multiplier les questions sont des pistes pour une évaluation plus solide.

**Exemple de code**

```
python -m app.evaluation.tracking ragas
```

**À retenir**

Pytest vérifie des assertions. RAGAS estime la qualité du RAG. MLflow conserve les résultats.

**Question du professeur**

Comment expliquer « Protocole d’évaluation » en une phrase ?

Pytest vérifie des assertions. RAGAS estime la qualité du RAG. MLflow conserve les résultats.

## Module 07 — Docker et déploiement

Construire et orchestrer.

### Dockerfile, image et conteneur

**Définition**

Un Dockerfile décrit une construction. Une image fournit le système de fichiers et la configuration. Un conteneur est une instance d’exécution.

**Pourquoi ?**

Emballer les dépendances et réduire les différences entre environnements.

**Comment ?**

Choisir une base → installer les dépendances → copier le nécessaire → lancer le processus → examiner ses logs.

**Dans notre projet**

Le frontend construit Vite puis sert les fichiers avec Nginx. Le backend fournit l’environnement de l’API et des workers.

**Exemple de code**

```
docker compose build api frontend
```

**À retenir**

Une image se partage. Un conteneur s’exécute et utilise un état propre.

**Question du professeur**

À quoi sert un volume Docker ?

À conserver un état lorsque le conteneur est recréé.

### Compose, volumes, ports et réseaux

**Définition**

Compose définit les services d’une application. Les réseaux connectent les services, les volumes persistent des données et les ports publiés donnent accès depuis l’hôte.

**Pourquoi ?**

Démarrer une pile avec une configuration commune et conserver son état entre exécutions.

**Comment ?**

Préparer .env → construire et démarrer → inspecter les services → vérifier les ports et la persistance.

**Dans notre projet**

Nginx transmet l’API à FastAPI. PostgreSQL stocke les données métier, Redis coordonne la file Celery, et ChromaDB conserve l’index vectoriel.

**Exemple de code**

```
docker compose up -d --build
docker compose ps
```

**À retenir**

Dans le réseau Compose, les services se joignent par leur nom de service.

**Question du professeur**

Comment expliquer « Compose, volumes, ports et réseaux » en une phrase ?

Dans le réseau Compose, les services se joignent par leur nom de service.

### Dépendances, health checks et logs

**Définition**

Un health check vérifie une propriété du service. Les dépendances de démarrage peuvent attendre un service sain ou une tâche terminée.

**Pourquoi ?**

Distinguer un processus démarré d’une application prête.

**Comment ?**

Vérifier la base → appliquer les migrations → attendre /ready → suivre les logs du service qui échoue.

**Dans notre projet**

La pile attend PostgreSQL et Redis et exécute une tâche Alembic. L’API, le frontend et le worker ont des sondes. Les profils qualité exposent MLflow et SonarQube.

**Exemple de code**

```
docker compose logs --tail=80 api worker
```

**À retenir**

Un état healthy dépend du test effectué par la sonde.

**Question du professeur**

Comment expliquer « Dépendances, health checks et logs » en une phrase ?

Un état healthy dépend du test effectué par la sonde.

## Module 08 — Concepts complémentaires

Exploiter et expliquer.

### FastAPI, Uvicorn et REST

**Définition**

FastAPI définit les routes et valide les données. Uvicorn exécute l’application ASGI. REST organise les échanges HTTP autour des ressources.

**Pourquoi ?**

Séparer le serveur, le contrat d’API et la logique métier.

**Comment ?**

Recevoir une requête → valider et autoriser → appeler la logique → retourner un statut et une réponse.

**Dans notre projet**

FastAPI expose /ready et /api/lab. En Compose, l’API place le travail long dans la file traitée par Celery.

**Exemple de code**

```
curl.exe http://localhost:8000/ready
```

**À retenir**

Le statut HTTP et le corps de la réponse décrivent ensemble le résultat de la requête.

**Question du professeur**

Pourquoi un score RAGAS élevé ne suffit-il pas ici ?

La mesure repose sur une question synthétique et le même modèle juge et génère.

### Observabilité et sécurité

**Définition**

L’observabilité rend l’état du système compréhensible via des signaux comme les logs et les métriques. Les secrets donnent un accès sensible.

**Pourquoi ?**

Détecter une panne, orienter un diagnostic et limiter les accès.

**Comment ?**

Vérifier readiness → lire les logs ciblés → comparer métriques et contexte → protéger et renouveler les secrets si nécessaire.

**Dans notre projet**

Le laboratoire agrège qualité, charge et évaluation. Le projet utilise des droits avant la récupération des passages, un mode privé et une configuration .env. Un outillage de traces centralisé est une piste d’évolution.

**À retenir**

Ne jamais enregistrer en clair les secrets ou les contenus privés dans un rapport de build.

**Question du professeur**

Comment expliquer « Observabilité et sécurité » en une phrase ?

Ne jamais enregistrer en clair les secrets ou les contenus privés dans un rapport de build.

### Versions, rollback et automatisation

**Définition**

Un rollback rétablit une version connue utilisable. Le code, l’image, la configuration et les migrations ont chacun leur propre version.

**Pourquoi ?**

Raccourcir une panne et éviter de restaurer un code incompatible avec les données.

**Comment ?**

Choisir une image validée → vérifier sa compatibilité avec le schéma → prévoir une sauvegarde → rétablir → tester avec une sonde.

**Dans notre projet**

Les tags d’images, compose.yaml, les migrations Alembic et les configurations VS Code documentent la pile. Un rollback de production automatisé est une évolution proposée.

**À retenir**

Restaurer une image ne restaure pas automatiquement la base de données.

**Question du professeur**

Comment expliquer « Versions, rollback et automatisation » en une phrase ?

Restaurer une image ne restaure pas automatiquement la base de données.

## Pipelines et architectures

### Workflow configuré

```mermaid
flowchart LR
N0_0["Push ou PR"] --> N0_1["quality"] --> N0_2["Ruff"] --> N0_3["Pytest et couverture"] --> N0_4["contrôles frontend"] --> N0_5["Playwright"] --> N0_6["k6"] --> N0_7["SonarQube conditionnel"] --> N0_8["containers"] --> N0_9["images API et web"] --> N0_10["GHCR hors PR"]
```


Push ou PR → quality → Ruff → Pytest et couverture → contrôles frontend → Playwright → k6 → SonarQube conditionnel → containers → images API et web → GHCR hors PR

### Architecture proposée

```mermaid
flowchart LR
N0_0["Développeur"] --> N0_1["GitHub"] --> N0_2["GitHub Actions"] --> N0_3["Ruff"] --> N0_4["Black"] --> N0_5["Pytest"] --> N0_6["Tests IA/RAGAS"] --> N0_7["MLflow"] --> N0_8["Docker"] --> N0_9["Déploiement"] --> N0_10["Monitoring"]
```


Développeur → GitHub → GitHub Actions → Ruff → Black → Pytest → Tests IA/RAGAS → MLflow → Docker → Déploiement → Monitoring

Les étapes peuvent être réparties entre plusieurs jobs et environnements. RAGAS et MLflow sont utilisés localement dans le protocole vérifié.

### Cycle CI/CD proposé

```mermaid
flowchart LR
N0_0["Code"] --> N0_1["Vérifier"] --> N0_2["Publier"] --> N0_3["Déployer"] --> N0_4["Observer"] --> N0_5["Corriger"]
```


Code → Vérifier → Publier → Déployer → Observer → Corriger

La boucle revient au développement après observation. Dans ce projet, le déploiement automatisé et le monitoring centralisé sont proposés.

### Ruff et Black

```mermaid
flowchart LR
N0_0["Code Python"] --> N0_1["Ruff lint"] --> N0_2["Formateur choisi"] --> N0_3["Vérification CI"]
```


Code Python → Ruff lint → Formateur choisi → Vérification CI

DocuFlow utilise le formateur Ruff. Black représente une alternative.

### Tests automatisés

```mermaid
flowchart LR
N0_0["Fonction"] --> N0_1["Pytest unitaire"] --> N0_2["API intégrée"] --> N0_3["Navigateur E2E"] --> N0_4["k6"]
```


Fonction → Pytest unitaire → API intégrée → Navigateur E2E → k6

Les blocs représentent des périmètres de vérification. Pytest et k6 mesurent des risques différents.

### Tracking MLflow

```mermaid
flowchart LR
N0_0["Expérience"] --> N0_1["Run"] --> N0_2["Paramètres et scores"] --> N0_3["Artefacts"] --> N0_4["Comparaison"]
```


Expérience → Run → Paramètres et scores → Artefacts → Comparaison

Les rapports conduisent à une comparaison documentée des fournisseurs et configurations.

### Évaluation RAGAS

```mermaid
flowchart LR
N0_0["Question de test"] --> N0_1["Passages récupérés"] --> N0_2["Réponse"] --> N0_3["Quatre métriques"] --> N0_4["MLflow"]
```


Question de test → Passages récupérés → Réponse → Quatre métriques → MLflow

La référence permet d’évaluer la qualité du contexte à côté de la réponse produite.

### Architecture Docker

```mermaid
flowchart LR
N0_0["Navigateur"] --> N0_1["Nginx"] --> N0_2["FastAPI"] --> N0_3["Redis et Celery"] --> N0_4["Traitement"]
```


Navigateur → Nginx → FastAPI → Redis et Celery → Traitement

PostgreSQL conserve les données métier et ChromaDB l’index des passages. Compose organise les services, les volumes et les sondes.

### Relations entre les outils

```mermaid
flowchart LR
N0_0["GitHub Actions"] --> N0_1["Pytest"] --> N0_2["Rapports de CI"]
N1_0["GitHub Actions"] --> N1_1["Docker"] --> N1_2["GHCR"]
N2_0["RAGAS local"] --> N2_1["MLflow"] --> N2_2["Laboratoire"]
```


GitHub Actions → Pytest → Rapports de CI

GitHub Actions → Docker → GHCR

RAGAS local → MLflow → Laboratoire

Le workflow réel produit les rapports de tests et les images. La branche RAGAS et MLflow s’exécute localement.

### CI et CD

| Critère | CI | CD |
| --- | --- | --- |
| Résultat | Changement vérifié | Version livrable ou déployée |
| DocuFlow | Jobs qualité et tests | Publication GHCR prévue, déploiement cible à configurer |

### Ruff et Black

| Critère | Ruff | Black |
| --- | --- | --- |
| Fonction | Lint et formatage | Formatage |
| DocuFlow | check et format --check en CI | Alternative étudiée |

### Tests unitaires, intégration et E2E

| Niveau | Périmètre | Exemple |
| --- | --- | --- |
| Unitaire | Règle isolée | Calcul ou extraction assemblée sur une entrée |
| Intégration | Composants qui collaborent | Route API et stockage temporaire |
| E2E | Parcours de bout en bout | Import et vérification dans Edge |

### MLflow et GitHub Actions

| Critère | MLflow | GitHub Actions |
| --- | --- | --- |
| Fonction | Historique des expériences | Orchestration des jobs |
| Sortie | Paramètres, métriques et artefacts | Logs, statut et livrables de CI |

### Pytest et RAGAS

| Critère | Pytest | RAGAS |
| --- | --- | --- |
| Contrôle | Assertion logicielle | Qualité de génération et récupération |
| Sortie | Succès ou échec d’un test | Scores selon un protocole |

### Docker et Docker Compose

| Critère | Docker | Docker Compose |
| --- | --- | --- |
| Périmètre | Construction et exécution des images | Configuration d’une pile de services |
| Exemple | Image backend | API, base, worker et réseau |

## Questions que le professeur peut poser

### Facile

- **Qu’est-ce qu’un dépôt Git ?** Un ensemble de fichiers suivis et leur historique versionné.
- **À quoi sert GitHub ?** À héberger un dépôt distant, collaborer et lancer des workflows.
- **Explique commit, push et pull.** Un commit enregistre localement. Un push envoie. Un pull récupère et intègre selon la configuration.
- **Qu’est-ce qu’une image Docker ?** Un paquet de fichiers et de paramètres à partir duquel un conteneur démarre.
- **Que signifie CI ?** Intégration continue. Le code est vérifié régulièrement par une suite automatisée.
- **À quoi sert Ruff ?** À analyser le code Python et, avec son formateur, à uniformiser son style.
- **Qu’est-ce qu’un runner ?** La machine ou l’environnement qui exécute les steps d’un job.
- **Qu’est-ce qu’un run MLflow ?** Une exécution accompagnée de paramètres, métriques et fichiers.
- **Que mesure Faithfulness ?** Le niveau d’appui des affirmations de la réponse sur le contexte fourni.

### Moyen

- **Que fait une PR ?** Elle propose une fusion, permet la relecture et déclenche les contrôles prévus.
- **Quand le workflow se déclenche-t-il ?** Sur push vers main ou master, tags v*, PR et lancement manuel.
- **Que se passe-t-il si Pytest échoue ?** Le job quality échoue et bloque containers. Les étapes always() peuvent encore produire les rapports.
- **Quel est le rôle de Black ici ?** C’est un formateur étudié. Le formateur du workflow réel est celui de Ruff.
- **Que prouve un E2E ?** Qu’un parcours défini fonctionne à travers les composants utilisés dans le scénario.
- **À quoi sert un volume Docker ?** À conserver un état lorsque le conteneur est recréé.
- **Quelle différence entre précision et rappel du contexte ?** La précision porte sur les passages utiles et leur ordre. Le rappel porte sur les informations nécessaires retrouvées.
- **Pourquoi séparer un paramètre d’une métrique ?** Le paramètre décrit ce qui est donné au système. La métrique décrit ce qui est mesuré.

### Avancé

- **Où se termine le pipeline réel ?** À la publication GHCR pour les événements éligibles. Le déploiement cible est une étape à ajouter.
- **Pourquoi RAGAS tourne-t-il en local ?** Le protocole réel utilise Ollama pour le juge et BGE-M3 pour les embeddings. Le runner de qualité ne charge pas cette pile.
- **Comment éviter une citation provenant du document d’un autre compte ?** Filtrer les droits avant la recherche et vérifier la citation dans l’index autorisé.
- **Pourquoi un score RAGAS élevé ne suffit-il pas ici ?** La mesure repose sur une question synthétique et le même modèle juge et génère.
- **Comment proposer un vrai déploiement continu ?** Ajouter un job cible, utiliser les digests d’images, contrôler les migrations et valider les sondes après déploiement.
- **Comment diagnostiquer une pile qui ne répond pas ?** Vérifier les ports et la readiness, lire les logs de l’API, puis contrôler les dépendances et les migrations.
- **Pourquoi versionner le corpus et le juge ?** Pour pouvoir reproduire la mesure et isoler les effets d’un changement.
- **Que peut indiquer une couverture élevée malgré un bug ?** Le code a pu être exécuté sans que les assertions vérifient le comportement défectueux.
- **Pourquoi la matrice du job containers est-elle utile ?** Elle utilise le même schéma de construction pour les contextes api et web.
- **Comment préparer un rollback fiable ?** Identifier une version compatible, préserver les données et vérifier les sondes et parcours après restauration.

## Quiz final

### 1. Que fait un commit Git ?

- A. Mémorise un état local indexé
- B. Publie une image OCI
- C. Déploie un conteneur

**Correction** · A. Un commit enregistre localement les changements indexés.

### 2. Quel est le rôle d’une pull request ?

- A. Créer un dossier
- B. Proposer une fusion et une relecture
- C. Démarrer Redis

**Correction** · B. Une PR rend la modification examinable avant intégration.

### 3. Si quality échoue, que fait containers ?

- A. Il publie quand même
- B. Il se lance deux fois
- C. Il attend un résultat réussi et est ignoré ici

**Correction** · C. La dépendance needs impose normalement le succès du job précédent.

### 4. Où placer un jeton SonarQube ?

- A. Dans les secrets GitHub
- B. Dans le YAML en clair
- C. Dans un tag Git

**Correction** · A. Les secrets sont injectés par GitHub lors de l’exécution.

### 5. Que fournit GHCR ?

- A. Un cluster de production
- B. Un registre d’images
- C. Un serveur Python de tests

**Correction** · B. GHCR stocke et distribue des images. Le workflow audité ne cible aucun serveur de production.

### 6. Quelle commande vérifie le format sans modifier le code ?

- A. ruff check --fix backend
- B. ruff format --check backend
- C. ruff format backend

**Correction** · B. Le mode --check signale les fichiers à formater sans les réécrire.

### 7. Quel formateur passe dans la CI réelle ?

- A. Black
- B. Pre-commit
- C. Ruff

**Correction** · C. Le workflow lance ruff format --check. Black est étudié comme alternative.

### 8. Quel niveau suit le parcours d’un utilisateur dans Edge ?

- A. Unitaire
- B. E2E
- C. Linting

**Correction** · B. Playwright pilote le navigateur sur un parcours complet.

### 9. Que mesure la couverture des branches ?

- A. Les chemins conditionnels exercés
- B. Les branches Git fusionnées
- C. Les conteneurs actifs

**Correction** · A. Elle observe quels embranchements du code les tests parcourent.

### 10. Comment interpréter p95 = 169 ms ?

- A. La moyenne est 169 ms
- B. Toutes les réponses prennent 169 ms
- C. 95 % des durées observées sont au plus à 169 ms

**Correction** · C. Le percentile appartient à un essai dont il faut préciser la charge.

### 11. Qu’est-ce qu’un artefact MLflow ?

- A. Un fichier associé à un run
- B. Un runner GitHub
- C. Un réseau Docker

**Correction** · A. Un rapport JSON est un exemple d’artefact.

### 12. Comment comparer deux runs proprement ?

- A. Changer le corpus entre les deux
- B. Utiliser le même protocole et documenter les versions
- C. Comparer seulement le nom des runs

**Correction** · B. Le corpus et les conditions de mesure doivent être explicités et comparables.

### 13. Quelle métrique concerne l’appui des affirmations sur le contexte ?

- A. Context Recall
- B. Answer Relevancy
- C. Faithfulness

**Correction** · C. La fidélité examine le soutien du contenu généré par les passages fournis.

### 14. Qu’indique un contexte avec beaucoup de passages utiles absents ?

- A. Un faible rappel du contexte
- B. Une fidélité nécessairement nulle
- C. Un débit réseau insuffisant

**Correction** · A. Le rappel vérifie la couverture des informations nécessaires à la référence.

### 15. Pourquoi l’essai RAGAS local appelle-t-il à la prudence ?

- A. Toute mesure RAGAS est inutilisable
- B. Il porte sur une question et utilise le même modèle pour répondre et juger
- C. Le LLM tourne sans Docker

**Correction** · B. Une seule observation et un juge non indépendant limitent la portée de la mesure.

### 16. Où conserver un état qui doit survivre à la recréation d’un conteneur ?

- A. Dans un tag
- B. Dans les logs
- C. Dans un volume

**Correction** · C. Un volume peut être remonté dans un nouveau conteneur.

### 17. Quel nom Compose utilise pour joindre PostgreSQL ?

- A. Le nom du service db
- B. Le nom du PDF
- C. Le port de l’interface Web

**Correction** · A. Les services utilisent la résolution DNS du réseau Compose.

### 18. Qui exécute un traitement long via la file ?

- A. Nginx
- B. Un worker Celery
- C. SonarScanner

**Correction** · B. Redis est le broker de file utilisé par Celery dans cette pile.

### 19. Qu’est-ce qu’Uvicorn ?

- A. Un modèle d’embeddings
- B. Un format de rapport
- C. Un serveur ASGI

**Correction** · C. Il exécute l’application FastAPI.

### 20. Que vérifier avant un rollback ?

- A. La compatibilité de l’image avec la configuration et le schéma
- B. Seul le nom du commit
- C. Seulement le thème du site

**Correction** · A. L’état des données peut rendre incompatible une ancienne image.

## Sources et résultats

- [Workflow analysé](../.github/workflows/quality.yml)
- [Configuration des outils](../backend/pyproject.toml)
- [Documentation qualité](../docs/quality.md)
- [Configuration Compose](../compose.yaml)
- [Plan et preuves locales](../PLAN.md)
- [Rapport RAGAS](../data/evaluation/ragas.json)
- [Couverture Python](../data/evaluation/coverage.xml)
- [Rapport k6 Compose](../data/evaluation/k6-compose.json)
- [Rapport SonarQube](../data/evaluation/sonar.json)

- [Git — Pro Git en français](https://git-scm.com/book/fr/v2)
- [GitHub Actions — concepts](https://docs.github.com/en/actions/get-started/understand-github-actions)
- [Ruff — documentation](https://docs.astral.sh/ruff/)
- [Black — documentation](https://black.readthedocs.io/en/stable/)
- [pre-commit — documentation](https://pre-commit.com/)
- [pytest — documentation](https://docs.pytest.org/en/stable/)
- [MLflow — Tracking](https://mlflow.org/docs/latest/ml/tracking/)
- [RAGAS — métriques](https://docs.ragas.io/en/stable/concepts/metrics/overview/)
- [Docker — Compose](https://docs.docker.com/compose/)
- [FastAPI — tutoriel](https://fastapi.tiangolo.com/tutorial/)
- [Uvicorn — configuration](https://www.uvicorn.org/settings/)
- [k6 — documentation](https://grafana.com/docs/k6/latest/)
- [SonarQube — Quality Gates](https://docs.sonarsource.com/sonarqube-server/quality-standards-administration/managing-quality-gates/introduction-to-quality-gates)
- [Playwright — guide](https://playwright.dev/docs/intro)
- [Vitest — guide](https://vitest.dev/guide/)
- [ChromaDB — documentation](https://docs.trychroma.com/docs/overview/introduction)
- [Ollama — documentation](https://docs.ollama.com/)
- [Celery — introduction](https://docs.celeryq.dev/en/stable/getting-started/introduction.html)

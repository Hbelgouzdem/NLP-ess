# Guide de révision DevOps et MLOps

1. Ouvrir `index.html` dans Edge, Chrome ou Firefox. Le site peut être ouvert directement depuis le dossier. Les polices, icônes, questions et chapitres sont fournis localement.
2. Suivre les modules, utiliser **Rechercher** ou la touche `/`, puis valider **Marquer comme révisé**. La progression et le thème sont mémorisés par le navigateur quand son stockage local est accessible.
3. Passer le **Quiz final** pour obtenir le score et les explications, puis préparer la soutenance avec les questions orales.

Pour servir le guide localement, depuis la racine du projet, exécuter `py -m http.server 8080` puis ouvrir <http://localhost:8080/deployment-study-guide/>. Cette variante permet aux liens de preuves d'accéder aux fichiers du dépôt. Les dossiers de rapports sont générés localement par DocuFlow AI.

## Livrables et structure

- `index.html`, `styles.css` et `app.js` forment l'interface et les interactions.
- `content.js` et `questions.js` contiennent les concepts, comparatifs, schémas et exercices.
- `GUIDE_REVISION.md` reprend le contenu pour lire et réviser dans VS Code.
- `fiche.html` permet d'imprimer le mémo A4. `FICHE_REVISION.pdf` contient la version prête à imprimer en deux pages.
- La [vue imprimable du guide complet](index.html#impression) rassemble les chapitres et les réponses orales pour un export via le navigateur.
- `assets/` contient Inter, JetBrains Mono et une sélection d'icônes Lucide, avec leurs licences.

La chaîne CI/CD proposée dans le guide sert à expliquer l'architecture. L'état du dépôt et les chiffres cités s'appuient sur le workflow, les fichiers de configuration, le plan et les rapports locaux de DocuFlow AI. Aucun service cloud ni installation front-end n'est requis pour utiliser le guide.

Les commandes Python utilisant `app.evaluation` se lancent depuis `backend/`, avec l'environnement Python de DocuFlow AI. Les commandes Git, Ruff, Pytest, npm et Docker Compose montrées ici se lancent depuis la racine du dépôt.

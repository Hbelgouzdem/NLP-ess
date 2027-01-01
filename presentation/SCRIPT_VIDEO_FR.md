# Script vidéo en français

Durée prévue de 13 min 45 s, sous le maximum de 14 min 15 s. Les plages comprennent la narration, les gestes et le temps laissé à l’écran. Relire les passages entre crochets avant de tourner.

## 00:00–01:10 · Le besoin

**Voix** — Houssam

> Bonjour, nous sommes le groupe 1 de l’EMSI Marrakech. Le projet DocuFlow AI répond à un besoin simple. Une facture reçue en PDF ou en photo doit pouvoir être lue, revue et exportée sans ressaisir tous ses champs. Nous allons suivre le même document de son import jusqu’à sa preuve et montrer comment nous vérifions le fonctionnement de la chaîne.

- **Capture** — Titre et tableau de bord.

- **Action** — Montrer les compteurs réels.

- **Animation** — Faire apparaître les étapes une à une.

- **Texte à l’écran** — DocuFlow AI · Groupe 1.

- **Transition** — Du besoin au premier import.

## 01:10–03:20 · Importer et lire

**Voix** — Zineb

> J’importe une facture synthétique et j’ajoute un fichier volontairement invalide. Chaque fichier a son propre résultat. La facture est conservée et mise en file de traitement. Le second fichier reçoit un motif de rejet. Si le PDF contient du texte utilisable, DocuFlow le lit directement. Une page scannée ou une image passe par l’OCR. Je peux ouvrir le texte extrait et repérer la page concernée.

- **Capture** — Modal d’import, résultat du lot et texte extrait.

- **Action** — Importer samples/pdf/invoice-en-2.pdf et un fichier invalide.

- **Animation** — Souligner les états du lot.

- **Texte à l’écran** — Import validé par fichier.

- **Transition** — Du texte au champ structuré.

## 03:20–05:45 · Vérifier et exporter

**Voix** — Zineb

> Voici les données extraites. J’ouvre la preuve associée au montant. Elle pointe vers la page de la facture. Je corrige ensuite un champ, j’enregistre la décision et j’ouvre l’historique. Les exports JSON, CSV et PDF sont disponibles depuis la pièce traitée. En mode complet, le modèle local peut proposer des valeurs. L’application garde la preuve du champ et valide la structure avant d’utiliser sa proposition.

- **Capture** — Écran de revue et fichier exporté.

- **Action** — Ouvrir la preuve, corriger, approuver et exporter.

- **Animation** — Zoom sur la preuve et le bouton PDF.

- **Texte à l’écran** — Source · Revue · Export.

- **Transition** — Des actions utilisateur à l’architecture.

## 05:45–08:00 · Architecture et traitement

**Voix** — Houssam

> Le navigateur appelle l’API FastAPI. PostgreSQL conserve la pièce, les champs et l’historique. Redis et Celery distribuent le traitement. Ollama exécute les modèles configurés. Lorsque la recherche vectorielle est disponible, ChromaDB reçoit uniquement les identifiants autorisés par la base SQL. La citation affichée doit correspondre au fragment indexé. Si un modèle est indisponible, les règles et la recherche lexicale restent utilisables.

- **Capture** — Schéma et code de l’index.

- **Action** — Montrer la requête SQL puis le filtre ChromaDB.

- **Animation** — Animer le flux entre les services.

- **Texte à l’écran** — React → API → file → traitement.

- **Transition** — Du traitement aux preuves de qualité.

## 08:00–10:15 · Tests et livraison

**Voix** — Houssam

> Le pipeline GitHub exécute les tests Python, les contrôles frontend et le scénario navigateur. Ruff analyse le code et k6 exerce l’API. Les résultats sont regroupés par exécution. SonarQube et RAGAS disposent aussi de modes de lancement dédiés. Je montre une exécution réelle et ses artefacts. GitHub publie les images Docker, et la VM est mise à jour séparément avec Compose.

- **Capture** — Actions GitHub et rapport réel.

- **Action** — Ouvrir les jobs et l’artefact docuflow-quality.

- **Animation** — Pointer les étapes successives.

- **Texte à l’écran** — CI · Tests · Rapports.

- **Transition** — Des images à la VM.

## 10:15–12:10 · Azure

**Voix** — Houssam

> Dans Azure, la machine virtuelle héberge la pile Compose. Le DNS public pointe vers cette VM et le proxy sert l’interface en HTTPS. J’ouvre le nom DNS, puis la sonde de disponibilité et l’application. La sonde vérifie les dépendances nécessaires au démarrage de l’API. Pour vérifier le parcours métier, on utilise la facture de démonstration.

- **Capture** — Vue VM, DNS Azure, page HTTPS.

- **Action** — Ouvrir le lien HTTPS et /ready.

- **Animation** — Transition du portail à l’application.

- **Texte à l’écran** — Belgium Central · HTTPS.

- **Transition** — Du déploiement aux limites.

## 12:10–13:45 · Bilan et contributions

**Voix** — Zineb

> La revue humaine reste importante lorsque le scan est peu lisible ou qu’une valeur ne peut pas être confirmée par une preuve. L’intérêt du projet est de conserver la source, de rendre l’erreur visible et de faciliter la correction. [Zineb ajoute une contribution réelle et vérifiable en une phrase.] [Houssam ajoute une contribution réelle et vérifiable en une phrase.] Merci de votre attention.

- **Capture** — Revue, puis titre de fin.

- **Action** — Montrer une preuve et revenir au tableau de bord.

- **Animation** — Fondu court.

- **Texte à l’écran** — Limites et contributions.

- **Transition** — Fin.

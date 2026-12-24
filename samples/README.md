# Échantillons synthétiques

42 pièces fictives en français, anglais et arabe. Les entrées comprennent le texte de référence, les champs annotés, le type, le gabarit et un repère de recherche unique. Les gabarits d'entraînement, de validation et de test sont disjoints. Les valeurs et structures restent simples et ne mesurent pas la généralisation à des documents réels.

Trois PDF prêts à importer figurent dans `pdf/`.

Depuis `backend`, exécuter `python -m app.evaluation.samples --output ../data/samples` pour produire les PDF. Le mode `--raster` produit des PDF numérisés avec la même vérité terrain. Les résultats générés restent dans `data/`.

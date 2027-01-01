# Méthodologie IA

Le moteur lit d'abord le texte PDF incorporé. Une page pauvre en texte ou contenant de grandes régions image est rendue et reconnue. Les boîtes sont normalisées dans le repère de l'aperçu, y compris après correction d'orientation. L'OCR Tesseract expose les packs réellement présents. Le profil qualité applique correction d'inclinaison, débruitage et contraste local. PaddleOCR 3 nécessite des modèles de détection et reconnaissance déjà téléchargés. Les profils utilisent des limites de résolution différentes. [Documentation PaddleOCR](https://www.paddleocr.ai/v3.0.0/en/version3.x/pipeline_usage/OCR.html)

La classification déterministe additionne des indices FR/EN/AR. LayoutLMv3 demande un checkpoint local compatible, son préprocesseur et ses correspondances de labels. Installer `torch`, `transformers` et `safetensors` dans l'environnement du worker pour cette option. Le notebook de recherche décrit l'entraînement sur annotations synthétiques et ses limites. L'inférence utilise les mots, l'image et les coordonnées, avec budget de 512 jetons.

## Activation locale avec Docker

Le fichier `compose.models.yaml` monte `data/models` en lecture seule dans l'API et le worker. Il attend les répertoires `PP-OCRv5_mobile_det`, `latin_PP-OCRv5_mobile_rec` et `layout-rvl`. Le premier profil fournit l'OCR pour le texte latin, dont le français. Tesseract reste disponible pour les autres écritures. Le checkpoint RVL-CDIP propose une classe que DocuFlow adopte quand elle concorde avec la classification métier ou complète un type inconnu.

```powershell
docker compose build api
docker build -t docuflow-backend:models -f backend/Dockerfile.models backend
docker compose -f compose.yaml -f compose.models.yaml up -d --no-build --wait api worker frontend
```

Les poids restent hors Git. Sources des modèles : [PP-OCRv5 détection](https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_det), [PP-OCRv5 reconnaissance latine](https://huggingface.co/PaddlePaddle/latin_PP-OCRv5_mobile_rec), [LayoutLMv3 RVL-CDIP](https://huggingface.co/davidhajdu/fine-tuned-rvl-cdip) et [préprocesseur LayoutLMv3](https://huggingface.co/microsoft/layoutlmv3-base).

Le mode rapide applique les règles et indexe le texte lexicalement. Le mode complet appelle Ollama avec un schéma JSON, puis valide la sortie avec Pydantic. Le repli est enregistré par tentative. Un champ renseigné sans source suffisante reste visible pour revue. Le signal de preuve combine une occurrence textuelle, sa région et la confiance native lorsqu'elle existe. Il ne s'agit pas d'une probabilité calibrée. [API Ollama et sorties structurées](https://github.com/ollama/ollama/blob/main/docs/api.md)

Commandes facultatives dans l'environnement du worker, pour activer les fournisseurs configurés.

```powershell
python -m pip install "paddlepaddle>=3,<4" "paddleocr>=3,<4"
python -m pip install "torch>=2,<3" "transformers>=4.48,<5" safetensors accelerate scikit-learn
```

La recherche combine mots clés et cosinus de vecteurs du même modèle/digest. Les fragments couvrent toutes les pages, avec recouvrement. L'assistant demande la sélection de citations contiguës et vérifie ces citations par comparaison littérale. Il présente des passages de repli si l'inférence n'est pas disponible. La similarité brute peut rapprocher deux pièces distinctes utilisant le même gabarit.

Depuis `backend`, exécuter `python -m app.evaluation.benchmark --ocr --models` pour mesurer le corpus synthétique. Chaque exécution indique les modèles, langues, tailles du jeu d'essai, métriques et cas indisponibles. Le repère de recherche exact fournit un contrôle positif simple. Une évaluation réelle doit inclure des paraphrases et du bruit plus représentatifs. La variation de gabarit évite de partager la mise en page entre les partitions. Les structures linguistiques restent proches.

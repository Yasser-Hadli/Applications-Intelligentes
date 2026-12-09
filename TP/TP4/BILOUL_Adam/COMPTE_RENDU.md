# TP4 — Distribuer MaintAI
Adam Biloul · EMSI Anfa · G1

Le package reprend le moteur de prédiction du binôme au TP2. La commande maintai-predict accepte les quatre mesures, charge les artefacts et affiche le risque, le seuil et la décision en JSON.

Depuis ce dossier, utiliser `python -m pip install -e .` pendant le développement. Le point d’entrée déclaré dans pyproject.toml appelle maintai.cli:main. L’installation éditable rend les modifications du dossier source immédiatement visibles.

Pour distribuer une version figée, construire le wheel avec `python -m pip wheel . --no-deps -w dist`, puis installer le .whl dans l’environnement cible. Le wheel maintai-0.1.0-py3-none-any.whl a été construit. Les poids du modèle sont fournis séparément. Définir MAINTAI_MODELS_DIR avec le chemin absolu du dossier models produit au TP2.

Exemple : `maintai-predict --temperature-c 72 --vibration-mm-s 6 --load-pct 85 --runtime-hours 15000`. Les dépendances API et développement sont proposées en options pour alléger l’installation du client en ligne de commande.

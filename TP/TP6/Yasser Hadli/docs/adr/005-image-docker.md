# ADR 005 : image Docker commune pour l'API et l'interface

Date : 09/12/2026 · Auteur : Yasser Hadli

## Contexte

MaintAI doit fournir une API FastAPI et une interface Streamlit avec des dépendances compatibles avec le modèle entraîné. Les données, le modèle et la clé API peuvent changer indépendamment du code et ne doivent pas être intégrés à l'image.

## Options étudiées

1. **Une image commune et deux services Compose** : une seule recette à construire et les mêmes versions de bibliothèques ; chaque service contient toutefois aussi les dépendances de l'autre.
2. **Deux images séparées** : chaque service ne contient que ses propres dépendances, au prix de deux recettes et d'une maintenance supplémentaire.

## Décision

Utiliser une image commune basée sur `python:3.11-slim`, avec les versions d'exécution fixées dans `requirements-docker.txt`, notamment `scikit-learn==1.8.0`. Docker Compose lance cette image une fois pour l'API et une fois pour Streamlit ; les services communiquent via `http://api:8000`. Les données et le modèle sont montés en lecture seule et la clé est transmise à l'API par `.env`.

## Conséquences

La construction et le déploiement sont simples, et les dépendances restent cohérentes entre les services. L'image est plus lourde qu'une image spécialisée et l'installation nécessite des données, un modèle et une configuration externes. Il faut conserver la compatibilité entre le modèle et les versions Python et scikit-learn, protéger `.env`, et tester le démarrage et les prédictions après chaque changement de dépendances ou de modèle.

# ADR 000 : conteneurisation de MaintAI

Date : 09/12/2026 · Auteur : Yasser Hadli

## Contexte
MaintAI doit exécuter une API FastAPI et une interface Streamlit dans un environnement reproductible, avec des bibliothèques compatibles avec le modèle entraîné. Les données, le modèle et la clé API doivent pouvoir être fournis séparément de l'image.

## Options étudiées
1. **Une image commune et deux services Docker Compose** : une seule image à maintenir et des dépendances cohérentes ; chaque service embarque toutefois aussi les dépendances de l'autre.
2. **Deux images séparées** : chaque service ne contient que ses propres dépendances, mais deux images doivent être construites et maintenues.

## Décision
Utiliser une image commune basée sur `python:3.11-slim` avec les versions de `requirements-docker.txt`, dont `scikit-learn==1.8.0`. Docker Compose lance deux services : l'API sur le port 8000 et l'interface sur le port 8501. L'interface appelle l'API à l'adresse `http://api:8000` ; le modèle et les données sont montés en lecture seule, et la clé API est fournie par `.env`.

## Conséquences
Cette solution simplifie la construction et le lancement de l'application tout en maintenant des versions cohérentes. L'image est plus lourde que des images spécialisées et nécessite des fichiers externes au lancement. Il faut vérifier la compatibilité du modèle avec les versions des bibliothèques, protéger la clé API et tester les services après chaque changement.

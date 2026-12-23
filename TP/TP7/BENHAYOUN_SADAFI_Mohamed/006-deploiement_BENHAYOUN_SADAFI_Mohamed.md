# ADR 006 : déployer par une image publiée et un tag, revenir en arrière par le tag

Date : 23/12/2026 · Auteurs : Mohamed BENHAYOUN SADAFI

## Contexte
MaintAI doit tourner sur un PC de déploiement où l'on ne veut ni le code source, ni Python, ni Git : seulement Docker. Il faut décider comment l'image et le modèle y arrivent, et comment revenir vite à la version précédente si une nouvelle version pose problème.

## Options étudiées
1. **Construire l'image sur le PC de déploiement** (`git clone` puis `docker compose up --build`) : rien à publier. Mais il faut le code et Git sur ce PC, chaque build prend du temps, et l'image construite peut différer de celle testée par la CI.
2. **Publier l'image sur ghcr.io depuis la CI, pour chaque tag `v*`, et la tirer par son nom** (`MAINTAI_IMAGE=ghcr.io/mohamed314159/maintai:v0.5.0` dans `.env`) : le PC n'a besoin que de Docker, de `compose.yaml` et de `.env` ; l'image déployée est exactement celle que la CI a construite après des tests verts. Mais il faut un registre, des droits de publication (`packages: write`) et un tag par version.
3. **Mettre le modèle dans l'image publiée** : un seul objet à livrer. Mais une image par entraînement, et un modèle lisible par quiconque a l'image (voir ADR 005).

## Décision
Option 2, avec le modèle hors de l'image comme dans l'ADR 005. La CI publie `ghcr.io/mohamed314159/maintai:<tag>` seulement pour un tag `v*` (run du tag `v0.5.0` vert) ; le PC de déploiement reçoit `compose.yaml`, un `.env` (nom de l'image et clé API), `models/` et `data/`, qui arrivent par des volumes en lecture seule. Raison principale : le PC de déploiement ne doit contenir que de quoi faire tourner le service, et l'image déployée doit être celle qui a passé les tests.

## Conséquences
- Mettre à jour : changer `MAINTAI_IMAGE` dans `.env` puis `docker compose up -d` (0.5.0 → 0.5.1 en environ 65 s).
- Revenir en arrière : remettre l'ancien tag dans `MAINTAI_IMAGE` et relancer (0.5.1 → 0.5.0 en environ 65 s), sans rien reconstruire.
- Un nouveau modèle se livre en remplaçant `models/` puis en redémarrant, sans nouvelle image.
- À surveiller : le journal `logs/` repart de zéro sur le PC de déploiement, donc la dérive (`maintai.drift`) y est mesurée sur les seuls relevés reçus là ; un tag publié ne doit jamais être réutilisé pour une autre image.

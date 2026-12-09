# ADR 005 · Déployer MaintAI avec une image commune à l’API et à l’interface

9 décembre 2026

## Contexte

L’API charge au démarrage un modèle sérialisé avec scikit-learn 1.8.0. L’interface Streamlit a besoin du CSV pour afficher les mesures et contacte l’API pour obtenir les prédictions.

## Options étudiées

1. Inclure le modèle et le CSV dans l’image simplifie le transfert initial, mais chaque changement de modèle ou de données impose une reconstruction.
2. Monter ces fichiers au démarrage permet de les mettre à jour indépendamment. L’hôte doit alors fournir les fichiers aux chemins convenus.

## Décision

Construire une image Python 3.11 contenant le code et les dépendances d’exécution aux versions figées. Avec Compose, lancer deux services depuis cette image, monter le modèle et les données en lecture seule et injecter la clé dans le service API via le fichier local `.env`.

## Conséquences

L’installation des dépendances reste en cache lors d’une modification du code. Pour déployer un nouveau modèle, il faut vérifier sa compatibilité avec la version de scikit-learn de l’image, remplacer les artefacts puis redémarrer l’API pour les recharger.

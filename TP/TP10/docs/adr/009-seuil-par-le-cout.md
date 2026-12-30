# ADR 009 : Choix du seuil de prédiction selon le coût

Date : 30/12/2026 · Auteur : Adam Biloul

## Contexte

Le modèle utilise initialement un seuil de 0,30.
Une panne non détectée coûte 10 000 DH et une fausse
alerte coûte 1 500 DH. Nous cherchons à réduire le coût
global pour l'atelier.

## Options étudiées

1. Conserver le seuil de 0,30
   - Rappel de 75 %
   - Coût de 433 000 DH

2. Choisir le seuil de 0,35 qui maximise le F1-score
   - F1-score de 0,683
   - Coût de 459 500 DH

3. Choisir le seuil de 0,15 qui minimise le coût
   - Rappel de 87,5 %
   - Coût de 348 500 DH

## Décision

Nous retenons le seuil de 0,15 car il présente le coût
le plus faible parmi les seuils évalués. Il est également
proche du seuil théorique de 0,130.

## Conséquences

- Économie de 84 500 DH pour 1 000 relevés.
- Réduction des pannes ratées de 34 à 17.
- Augmentation des fausses alertes de 62 à 119.
- Augmentation du nombre total d'alertes de 164 à 238.
- Nécessité de surveiller la charge de travail des techniciens.

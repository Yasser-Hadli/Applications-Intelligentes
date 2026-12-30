# Fiche du modèle : MaintAI, prédiction de panne

Version : 1.0.0 · Date : 30/12/2026 · Équipe : Adam Biloul, Mohamed Benhayoun Sadafi et Yasser Hadli

## Ce que fait le modèle

MaintAI utilise une régression logistique avec standardisation
des variables pour estimer la probabilité de panne d'une machine
industrielle à partir des relevés de ses capteurs.

Le modèle génère une alerte lorsque la probabilité atteint
le seuil défini. Le technicien reste responsable de la décision
d'intervention.

## Données

Les données sont synthétiques et générées par maintai/dataset.py.

- Nombre total de relevés : 5 000
- Entraînement : 4 000 relevés (80 %)
- Test : 1 000 relevés (20 %)
- Nombre de pannes : 678
- Taux de panne : 13,56 %
- Variable cible : failure (0 ou 1)

| Variable | Description | Unité |
|---|---|---|
| temperature_c | Température | °C |
| vibration_mm_s | Vibrations | mm/s |
| load_pct | Charge | % |
| runtime_hours | Durée de fonctionnement | heures |

## Performances

Résultats obtenus sur les 1 000 relevés du jeu de test.

| Métrique | MaintAI | Jamais de panne |
|---|---:|---:|
| Exactitude | 86,4 % | 86,4 % |
| Rappel | 87,5 % | 0 % |
| Précision | 50 % | 0 % par convention |
| F1-score | 0,636 | 0 |

Matrice de confusion du modèle :

- Vrais positifs : 119
- Faux positifs : 119
- Faux négatifs : 17
- Vrais négatifs : 745

Malgré une exactitude identique à celle de la méthode de
référence, MaintAI détecte 119 pannes sur 136.

## Seuil d'alerte

Seuil utilisé : 0,15

Le seuil a été choisi selon une approche économique
documentée dans l'ADR 009.

- Coût d'une panne ratée : 10 000 DH
- Coût d'une fausse alerte : 1 500 DH
- Seuil théorique : 0,130
- Coût au seuil initial de 0,30 : 433 000 DH
- Coût au seuil retenu : 348 500 DH
- Économie estimée : 84 500 DH pour 1 000 relevés

## Ce qui compte pour le modèle

Les coefficients et l'importance par permutation donnent
le même classement.

| Variable | Coefficient | Permutation |
|---|---:|---:|
| Vibrations | 2,164 | 0,519 |
| Température | 1,370 | 0,171 |
| Charge | 1,248 | 0,162 |
| Heures de fonctionnement | 0,718 | 0,055 |

La route POST /v1/explain permet d'obtenir les contributions
individuelles des variables au logit pour comprendre une alerte.

## Limites

- Les données sont synthétiques et ne garantissent pas
  les mêmes performances en environnement industriel réel.
- Certaines variables sont absentes, notamment l'humidité,
  l'historique de maintenance et le type de machine.
- Les prédictions peuvent être moins fiables pour des valeurs
  éloignées des plages d'entraînement.
- Le seuil retenu entraîne un nombre important de fausses alertes.
- Les contributions expliquent le comportement du modèle
  sans établir les causes physiques d'une panne.

## Usage prévu

MaintAI est destiné à la maintenance prédictive et à l'aide
à la décision pour les techniciens industriels.

Le modèle permet de prioriser les contrôles des machines.
Il ne doit pas être utilisé pour arrêter automatiquement
une machine ou remplacer l'expertise d'un technicien.

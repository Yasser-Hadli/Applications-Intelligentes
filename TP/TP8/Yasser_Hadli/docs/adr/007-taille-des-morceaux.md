# ADR 007 : taille des morceaux pour la recherche documentaire

Date : 23/12/2026 · Auteur : Yasser Hadli

## Contexte

MaintAI doit retrouver des passages de maintenance à partir de questions, avec le modèle `qwen3-embedding:0.6b`. Le découpage modifie le contexte disponible et le nombre de vecteurs ; il faut choisir une configuration pour le futur RAG du TP9.

## Options étudiées

1. **30 mots, chevauchement 10** : 118 morceaux, vecteurs de 1 024 dimensions, construction en 107 s, hit@1 de 8/15 (0,53) et hit@3 de 12/15 (0,80). Les passages sont courts, mais la réponse peut se retrouver dans un autre morceau que celui sélectionné.
2. **150 mots, chevauchement 30** : 22 morceaux, vecteurs de 1 024 dimensions, construction en 75 s, hit@1 de 10/15 (0,67) et hit@3 de 13/15 (0,87). Les passages apportent davantage de contexte mais peuvent mélanger plusieurs sujets et occuper plus de place dans le contexte du LLM.

Ces mesures proviennent du corpus fourni et de ses 15 questions, avec les commandes d'évaluation du starter. Un hit exige la bonne source et la présence de la réponse attendue ; ce n'est pas une mesure de la qualité d'une réponse générée. Les durées sont celles d'une seule construction par configuration, et ne constituent pas une comparaison de performance stable.

## Décision

Retenir **150 mots avec un chevauchement de 30 mots** : cette configuration obtient les meilleurs hit@1 et hit@3 sur ce jeu tout en produisant moins de morceaux. L’index a été reconstruit avec cette configuration ; le même modèle d’embedding est utilisé pour les documents et les questions.

## Conséquences

Le futur RAG du TP9 disposera de passages plus contextualisés, mais devra gérer davantage de texte par résultat et vérifier les sources et la pertinence des informations transmises au LLM. Deux questions restent ratées à hit@3, notamment celle des chiffons huileux : il faudra surveiller les échecs de recherche et réévaluer le choix sur davantage de questions et de documents. Ces résultats ne garantissent ni la justesse ni la sécurité des réponses générées.

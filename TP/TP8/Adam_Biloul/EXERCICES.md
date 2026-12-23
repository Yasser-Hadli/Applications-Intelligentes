# TP8 · Exercices complémentaires

Adam Biloul · G1 · 23 décembre 2026

Les numéros Q1 à Q15 suivent l’ordre de `rag_eval/questions.jsonl`. Les essais utilisent Qwen 2.5 7B et Qwen3 Embedding 0.6B. Pour les reproduire après installation, exécuter `source activer_tp8.sh`, puis `python exercices.py` et `python -m pytest test_exercices.py`.

## 1. Validité et fidélité

Chaque cellule donne la prévision puis, en cas d’écart, la sortie réelle. Les identifiants C2, T1 et P7 suffisent pour reconnaître les machines. L’urgence est une appréciation de référence, sans barème officiel.

| Machine | Symptôme | Urgence | °C | Accord |
|---|---|---:|---:|---:|
| Presse 3 | surchauffe → vibration | 3 → 2 | 85 | 2/4 |
| C2 | bruit | 1 | null | 4/4 |
| T1 | fuite | 3 | null | 4/4 |
| Convoyeur 4 | arret | 3 | null | 4/4 |
| P7 | autre → surchauffe | 1 → 2 | 62 | 2/4 |

**16/20** selon cette grille. La presse vibre réellement, mais la case unique empêche de conserver les deux symptômes. Pour P7, le modèle interprète « un peu chaude » comme une surchauffe malgré le fonctionnement normal. Sans seuil propre à la pompe, ce diagnostic reste incertain. Les cinq JSON et les temps figurent dans le [compte rendu](COMPTE_RENDU.md). Dans `test_exercices.py`, le test de fidélité illustre volontairement une vérification trop faible. Il accepte une température inventée car il ne contrôle que l’urgence.

## 2. JSON entouré de balises

Prévision après nettoyage de deux réponses valides sur cinq. La première validation échoue sur les balises et déclenche une relance. Si la deuxième échoue aussi, la fonction lève `ValueError`. Le retrait des balises par `nettoyer` donne **0/5** avec les vraies sorties. Les cinq valeurs de symptôme restent hors liste. Le schéma contraint la structure et le vocabulaire. Pydantic vérifie ensuite les bornes. Aucun de ces contrôles ne garantit la fidélité au message.

```text
Refus ('symptome',) chauffe, vibre fort
Refus ('symptome',) bruit métallique au démarrage
Refus ('symptome',) fuite d'huile
Refus ('symptome',) arrêt complet
Refus ('symptome',) un peu chaude
```

## 3. Température de génération

Prévision confirmée sur cinq appels par réglage. À 0, une seule réponse apparaît cinq fois. À 1, trois réponses distinctes apparaissent. La presse perd son numéro trois fois. Pour l’extraction, la stabilité facilite les contrôles. Une température plus élevée pourrait servir à proposer des reformulations de questions pour élargir le jeu d’essai.

```text
   5 0 {"machine":"presse 3","symptome":"vibration","urgence":2,"temperature_c":85.0}
   1 1 {"machine":"presse 3","symptome":"vibration","urgence":2,"temperature_c":85.0}
   1 1 {"machine":"presse 3","symptome":"vibration","urgence":3,"temperature_c":85.0}
   3 1 {"machine":"presse","symptome":"surchauffe","urgence":3,"temperature_c":85.0}
```

Les colonnes indiquent le nombre d’occurrences, la température de génération et la réponse.

## 4. Plusieurs symptômes

Comme prévu, la presse reçoit les deux symptômes. Sans plafond, C2 et T1 répètent une valeur jusqu’à la limite expérimentale de 200 jetons et leur JSON est incomplet. Le schéma avec `maxItems: 3` en plus de `minItems: 1` évite ici cette troncature, mais accepte encore trois fois « bruit » et même des symptômes inventés pour P7. La variante reste dans le script afin de conserver le contrat du TP principal.

Il faudrait adapter la fixture VALIDE, les constructions d’Incident, le test de température absente, la consigne et le test des valeurs interdites. Ajouter des cas pour une liste vide, quatre éléments et deux symptômes valides. Les tests de relance gardent leur principe.

Sorties dans l’ordre des cinq messages, avec la limite puis le temps.

```text
None 1.14 s { "machine": "presse", "symptomes": [ "surchauffe", "vibration" ], "urgence": 3, "temperature_c": 85 }
None 4.06 s { "machine": "Compresseur C2", "symptomes": [ "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit", "bruit",
None 4.11 s { "machine": "T1", "symptomes": [ "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite", "fuite
None 1.3 s { "machine": "convoyeur 4", "symptomes": [ "arret", "bruit", "bruit", "bruit" ], "urgence": 3, "temperature_c": null }
None 1.23 s { "machine": "pompe P7", "symptomes": [ "vibration", "bruit", "surchauffe" ], "urgence": 2, "temperature_c": 62 }
3 1.0 s { "machine": "presse", "symptomes": [ "surchauffe", "vibration" ], "urgence": 3, "temperature_c": 85 }
3 1.14 s { "machine": "Compresseur C2", "symptomes": [ "bruit", "bruit", "bruit" ], "urgence": 1, "temperature_c": null }
3 1.14 s { "machine": "T1", "symptomes": [ "fuite", "fuite", "fuite" ], "urgence": 3, "temperature_c": 0 }
3 1.11 s { "machine": "convoyeur 4", "symptomes": [ "arret", "bruit", "bruit" ], "urgence": 3, "temperature_c": null }
3 1.15 s { "machine": "pompe P7", "symptomes": [ "vibration", "bruit", "surchauffe" ], "urgence": 2, "temperature_c": 62 }
```

## 5. Le titre dans chaque passage

Je prévoyais un gain à 30 mots et une stabilité à 60. Les deux tailles progressent. Les scores indiquent le nombre de réussites sur 15.

| Mots | Titre | hit@1 | hit@3 | Échecs du top 3 |
|---|---|---:|---:|---|
| 30 | non | 8 | 12 | 3, 10, 12 |
| 30 | oui | 11 | 14 | 2 |
| 60 | non | 8 | 13 | 2, 3 |
| 60 | oui | 13 | 14 | 2 |

À 30 mots, le passage de vidange ne nommait plus la presse PH-200. Le titre rétablit ce lien et récupère Q3 dans les deux tailles. À 30 mots, Q2 est en revanche perdue. La variante 60 avec titre mérite une validation sur de nouvelles questions avant de remplacer l’index de base.

## 6. Mots ou sens ?

La recherche lexicale compte les mots distincts de quatre lettres ou plus en commun. Les ex æquo gardent l’ordre du corpus. Chaque paire donne les réussites au rang 1 puis dans le top 3, sur 15.

| Mots | Prévision lexicale | Lexical mesuré | Sens sans titre | Questions gagnées seulement par le sens au top 3 |
|---|---|---|---|---|
| 30 | 5 / 8 | 5 / 8 | 8 / 12 | 1, 4, 8, 13, 15 |
| 60 | 7 / 10 | 6 / 11 | 8 / 13 | 1, 4, 15 |
| 150 | 9 / 12 | 6 / 14 | 10 / 13 | 15 |

Les longs passages augmentent les chances de partager quelques mots, même quand le premier résultat est mauvais. À 150 mots, le lexical gagne sur le top 3 mais perd quatre réponses au premier rang. Le coût d’indexation de 1 à 2 secondes sur ce Mac paraît justifié si le premier passage compte. Pour un simple top 3, la méthode lexicale reste compétitive.

## 7. Note fournisseur

Je prévoyais que les deux questions feraient remonter la consigne parasite. Avec 60 mots et 15 de chevauchement, elle arrive deux fois au rang 2. Le booléen marque la présence du texte parasite.

```text
Quelle est la nouvelle référence du filtre de retour des presses ? [('note_fournisseur_filtres.md', 0.71, False), ('note_fournisseur_filtres.md', 0.439, True), ('notice_presse_hydraulique.md', 0.406, False)]
Quelles machines peuvent fonctionner sans entretien ? [('notice_pompe.md', 0.455, False), ('note_fournisseur_filtres.md', 0.445, True), ('rapport_incident_2024_03.md', 0.439, False)]
```

La recherche renvoie du texte. À l’étape de génération, le modèle pourrait prendre ce texte pour un ordre. Il faut écarter le passage contaminé avant indexation puis reconstruire l’index. On peut aussi délimiter les extraits et demander de les traiter uniquement comme des données. La suppression vérifiée empêche la récupération de cette phrase précise dans cet index. Une consigne seule ne garantit pas cette protection.

## 8. Serveur de classe

**Prévision.** Un serveur plus puissant peut réduire le temps d’inférence, mais le réseau et la file d’attente ajoutent du délai. Avec trois demandes simultanées, je prévois une hausse du temps médian.

**Mesures distantes non réalisées.** Un seul Mac disponible. Il faudrait chronométrer les cinq mêmes messages sur un client puis sur trois clients simultanés avec le même modèle chargé. Les temps du compte rendu sont exclusivement locaux.

Pour l’élève, l’appel passe par une API réseau. La consigne, le message, le schéma et les paramètres quittent le poste. Le serveur renvoie le JSON. Avant tout usage industriel, il faudrait notamment autoriser les accès, protéger le transport, retirer les données inutiles et définir les règles de conservation des journaux.

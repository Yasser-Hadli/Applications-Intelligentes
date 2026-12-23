# ADR 007 — Taille des morceaux de l’index MaintAI

23/12/2026 · Adam Biloul · G1

## Contexte

MaintAI devra fournir au modèle les passages qui justifient sa réponse. Un passage trop court peut séparer la machine de sa consigne, tandis qu’un passage long peut mélanger plusieurs sujets. Le test exige la bonne source et la présence du texte attendu dans un même passage.

## Options étudiées

Mesures locales sur les 15 questions de `rag_eval/questions.jsonl`, avec `qwen3-embedding:0.6b` et sans ajout de titre.

| Mots | Chevauchement | Morceaux | Indexation | hit@1 | hit@3 |
|---:|---:|---:|---:|---:|---:|
| 30 | 10 | 118 | 2 s | 8/15 | 12/15 |
| 60 | 15 | 55 | 2 s | 8/15 | 13/15 |
| 150 | 30 | 22 | 1 s | 10/15 | 13/15 |

## Décision

Pour l’index de base, retenir **150 mots avec 30 mots de chevauchement**. À couverture identique dans les trois premiers résultats, cette configuration place deux réponses de plus au premier rang que celle de 60 mots. Pour la question sur les vibrations, la consigne attendue passe du troisième au premier rang entre 30 et 150 mots.

```bash
python -m maintai.rag.index --taille 150 --chevauchement 30
```

## Conséquences

Trois passages peuvent représenter jusqu’à 450 mots à lire en séance 11, contre 180 avec des passages de 60 mots. Les questions sur les chiffons souillés et la courroie du C1 sortent du top 3 avec 150 mots. Il faudra mesurer le délai de génération et la fidélité des réponses, puis tester l’ajout du titre sur des questions inédites. Une seule question déplace le taux de 6,7 points et les durées sont arrondies à la seconde.

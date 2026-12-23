# ADR 007 : taille des morceaux de l'index

Date : 23/12/2026 · Auteurs : Mohamed BENHAYOUN SADAFI

## Contexte
La recherche par le sens découpe les 19 documents du corpus en morceaux de N mots, transforme chacun en vecteur (`qwen3-embedding:0.6b`, 1024 nombres) et rend les k morceaux les plus proches de la question. La taille des morceaux décide si le bon passage est retrouvé, et combien de texte on donnera ensuite au LLM ; il faut la choisir avec des mesures, sur les 15 questions de `rag_eval/questions.jsonl`.

## Options étudiées
1. **30 mots, chevauchement 10** : 118 morceaux, index en 27 s, hit@1 = 0.53 (8/15), hit@3 = 0.73 (11/15). Morceaux précis et courts à donner au LLM, mais la réponse est souvent coupée de la phrase qui porte les mots de la question : le moins bon partout.
2. **60 mots, chevauchement 15** (valeur par défaut) : 55 morceaux, index en 14 s, hit@1 = 0.60 (9/15), hit@3 = 0.87 (13/15). Bon compromis, morceaux encore courts.
3. **150 mots, chevauchement 30** : 22 morceaux, index en 11 s, hit@1 = 0.67 (10/15), hit@3 = 0.87 (13/15). Le meilleur hit@1, le même hit@3 que 60 ; mais chaque morceau contient presque toute une notice, donc beaucoup de texte à donner au LLM et des sujets mélangés.

## Décision
Option 3 : 150 mots, chevauchement 30. Raison principale : c'est la seule taille qui place le bon document en tête pour 10 questions sur 15, avec le même hit@3 que 60 mots, et les documents du corpus sont de courtes notices (500 à 1000 caractères pour la plupart), qu'un morceau de 150 mots couvre presque entières.

## Conséquences
- Index plus petit et plus rapide à reconstruire (22 morceaux, 11 s).
- Le LLM recevra plus de texte par morceau : réponses plus lentes avec `qwen2.5:1.5b`, et risque qu'il se perde dans un morceau qui mélange plusieurs consignes.
- Restent ratées même à k = 3 : « Où faut-il jeter les chiffons pleins d'huile ? » et « Quand a-t-on changé la courroie du compresseur C1 ? ».
- À refaire si le corpus change (longs manuels) : relancer `python -m maintai.rag.index --taille ... --chevauchement ...` puis `python -m maintai.rag.evaluate` et `-k 1`, et comparer avec ce tableau.

# ADR 008 : réponses et citations de l'assistant

Date : 30/12/2026 · Auteurs : Mohamed Benhayoun Sadafi

## Contexte
L'assistant de maintenance doit répondre à partir des seuls documents de l'atelier et un technicien doit pouvoir vérifier chaque réponse. Une réponse inventée ou une fuite d'un document réservé peut conduire à une mauvaise intervention sur une machine.

## Options étudiées
1. Réponse libre du LLM, sans sources : simple, mais invérifiable et sensible aux inventions.
2. Réponse JSON imposée `{reponse, sources}` avec sources vérifiées par le code : un peu plus de code, mais chaque réponse est liée à des documents réellement donnés au modèle.
3. Laisser le LLM décider seul s'il a trouvé : aucun seuil à régler, mais le modèle répond même quand les morceaux sont hors sujet.

## Décision
Option 2, avec :
- **k = 3** morceaux de 150 mots (chevauchement 30, ADR 007) : assez de contexte pour une procédure, une consigne courte pour qwen2.5:1.5b ;
- **SCORE_MIN = 0,35** (cosinus) : sous ce seuil le morceau n'est pas donné au LLM ;
- **citations** = noms de fichiers du corpus, sans doublon, filtrés : seules restent celles qui figurent parmi les morceaux donnés ;
- **rien de pertinent** (aucun morceau au-dessus du seuil, JSON invalide ou plus aucune source valide) : réponse fixe « Je ne trouve pas la réponse dans les documents. », sans appeler le LLM dans le premier cas.

Valeurs reprises du starter, non remesurées sur `rag_eval` pour ce rendu.

## Conséquences
Chaque réponse affichée cite au moins un document réel, et le refus est la sortie par défaut plutôt qu'une invention. En contrepartie, un seuil trop haut fera refuser des questions couvertes ; la citation ne garantit pas la fidélité de la phrase. À surveiller : le taux de « Je ne trouve pas » sur `rag_eval/questions.jsonl` et la fidélité des réponses jugée à la main.

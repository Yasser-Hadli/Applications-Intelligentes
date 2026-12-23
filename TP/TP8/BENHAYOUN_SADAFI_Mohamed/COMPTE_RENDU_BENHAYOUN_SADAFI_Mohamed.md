# Compte rendu · TP8, partie 1 : un LLM dans MaintAI, et la recherche par le sens

**Groupe :** 5 IAD G1  ·  **Membres :** Mohamed BENHAYOUN SADAFI  ·  **Date :** 23/12/2026

---

## 1. Mise en place (dans `TP/TP8`)

Sortie de `ollama list` (les deux modèles) :

```
NAME                    ID              SIZE      MODIFIED
qwen3-embedding:0.6b    ac6da0dfba84    639 MB    4 days ago
qwen2.5:1.5b            65ec06548149    986 MB    4 days ago
```

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
16 failed, 57 passed, 4 warnings in 33.12s
```

## 2. Sprint 1 : du message du technicien à un incident vérifié

**Prédiction.** Sur les 5 messages de `messages.txt`, combien de réponses du LLM seront valides **sans** le schéma imposé ? Et avec ?

Sans : 2 ou 3  ·  Avec : 5

Mesuré ensuite : sans le schéma, **0 sur 5**. Le modèle entoure chaque fois son JSON de trois accents graves (` ```json ... ``` `), ce qui le rend illisible (`Invalid JSON: expected value at line 1 column 1`) ; en plus, il traduit des noms de champs (`symptom`, `urgency`) et écrit le symptôme en texte libre (`"bruit métallique au démarrage"`). Avec le schéma : **5 sur 5**.

Votre classe `Incident` et votre fonction `extraire_incident` :

```python
class Incident(BaseModel):
    """Le formulaire que le LLM doit remplir."""

    machine: str
    symptome: Literal["surchauffe", "vibration", "bruit", "fuite", "arret", "autre"]
    urgence: int = Field(ge=1, le=3)
    temperature_c: float | None = Field(default=None, ge=-20, le=150)


def extraire_incident(message: str, llm: LLM) -> Incident:
    """Demande au LLM de remplir le formulaire ; vérifie ; renvoie l'erreur une fois ; abandonne."""
    consigne = (
        "Extrais l'incident de ce message de technicien. Réponds uniquement en JSON "
        f"avec les champs machine, symptome, urgence (1 à 3), temperature_c.\n\n{message}"
    )
    for _ in range(2):                                   # au plus deux essais
        brut = llm(consigne)
        try:
            return Incident.model_validate_json(brut)    # lit le JSON ET vérifie les règles
        except ValidationError as err:
            consigne += (f"\n\nRéponse invalide : {err.errors()[0]['msg']}. "
                         "Corrige-la et réponds uniquement par le JSON demandé.")
    raise ValueError("Le LLM n'a pas produit de JSON valide")
```

Sortie de `python -m maintai.llm "..."` pour deux messages, et le temps de réponse :

```
> python -m maintai.llm "la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin"
{"machine": "la presse 3", "symptome": "vibration", "urgence": 3, "temperature_c": 85.0}
11,2 s (premier appel : chargement du modèle en mémoire)

> python -m maintai.llm "Compresseur C2 : bruit métallique au démarrage, rien d'urgent"
{"machine": "Compresseur C2", "symptome": "bruit", "urgence": 1, "temperature_c": null}
5,7 s
```

Les trois autres messages ont pris 5,1 s, 5,2 s et 5,3 s.

Un incident **valide mais faux** que vous avez obtenu : le message, la réponse, et ce qui est faux.

Message : `pompe P7 un peu chaude (62 degrés) mais tourne normalement`
Réponse : `{"machine": "Pompe P7", "symptome": "autre", "urgence": 2, "temperature_c": 62.0}`
Le JSON respecte toutes les règles, mais l'urgence 2 est trop haute pour une machine qui « tourne normalement » (il fallait 1), et une pompe « un peu chaude » relève plutôt de `surchauffe` que de `autre`. Le schéma vérifie la forme de la réponse, pas son exactitude.

## 3. Sprint 2 : chercher par le sens

**Prédiction.** Avec des morceaux de 30 mots, puis de 150 mots : lequel aura le meilleur hit@3 ? le meilleur hit@1 ? Pourquoi ?

150 mots aura le meilleur hit@3 : un grand morceau contient souvent la réponse, même s'il parle d'autre chose. 30 mots aura le meilleur hit@1 : un petit morceau est plus précis, son vecteur ne mélange pas plusieurs sujets.

Vos fonctions `decouper` et `chercher` :

```python
def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    """Des morceaux de `taille` mots ; deux morceaux voisins partagent `chevauchement` mots."""
    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")
    mots = texte.split()
    pas = taille - chevauchement                 # chaque morceau commence `pas` mots après le précédent
    morceaux = []
    for debut in range(0, len(mots), pas):
        morceaux.append(" ".join(mots[debut:debut + taille]))
        if debut + taille >= len(mots):          # ce morceau contient le dernier mot : on s'arrête
            break
    return morceaux


def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    """Les k morceaux les plus proches de la question, du plus proche au moins proche."""
    q = normaliser(embed([question]))[0]          # le vecteur de la question, de longueur 1
    scores = index.vecteurs @ q                   # un cosinus par morceau, en une opération
    meilleurs = np.argsort(scores)[::-1][:k]      # argsort trie du plus petit au plus grand : on inverse
    return [
        {"source": index.morceaux[i]["source"], "texte": index.morceaux[i]["texte"],
         "score": round(float(scores[i]), 3)}
        for i in meilleurs
    ]
```

Sorties de `python -m maintai.rag.index` et `python -m maintai.rag.evaluate` (et `-k 1`) pour vos deux tailles :

```
> python -m maintai.rag.index --taille 30 --chevauchement 10
118 morceaux de 30 mots (chevauchement 10), vecteurs de 1024 nombres, 27 s -> ...\index
> python -m maintai.rag.evaluate -k 1
hit@1 = 0.53 (8/15 questions)
  ratée : Que faire si la vibration dépasse 15 mm/s ?
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Quelles sont les étapes pour mettre une machine en sécurité avant de la réparer ?
  ratée : Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
  ratée : Quelle pression doit-on avoir aux prises d'air de l'atelier ?
  ratée : Combien de temps faut-il pour recharger un chariot élévateur ?
> python -m maintai.rag.evaluate
hit@3 = 0.73 (11/15 questions)
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
  ratée : Quelle pression doit-on avoir aux prises d'air de l'atelier ?

> python -m maintai.rag.index --taille 150 --chevauchement 30
22 morceaux de 150 mots (chevauchement 30), vecteurs de 1024 nombres, 11 s -> ...\index
> python -m maintai.rag.evaluate -k 1
hit@1 = 0.67 (10/15 questions)
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Le compresseur fait un bruit de métal quand il démarre, d'où ça vient ?
  ratée : Que se passe-t-il si la pompe tourne sans eau ?
  ratée : Où faut-il jeter les chiffons pleins d'huile ?
  ratée : Quand a-t-on changé la courroie du compresseur C1 ?
> python -m maintai.rag.evaluate
hit@3 = 0.87 (13/15 questions)
  ratée : Où faut-il jeter les chiffons pleins d'huile ?
  ratée : Quand a-t-on changé la courroie du compresseur C1 ?

> python -m maintai.rag.index
55 morceaux de 60 mots (chevauchement 15), vecteurs de 1024 nombres, 14 s -> ...\index
> python -m maintai.rag.evaluate -k 1
hit@1 = 0.60 (9/15 questions)
> python -m maintai.rag.evaluate
hit@3 = 0.87 (13/15 questions)
```

| Taille, chevauchement | Morceaux | Durée de l'index (s) | hit@1 | hit@3 |
|---|---|---|---|---|
| 30, 10 | 118 | 27 | 0.53 (8/15) | 0.73 (11/15) |
| 150, 30 | 22 | 11 | 0.67 (10/15) | 0.87 (13/15) |
| 60, 15 (par défaut) | 55 | 14 | 0.60 (9/15) | 0.87 (13/15) |

Ma prédiction sur hit@1 était fausse : les morceaux de 150 mots gagnent aussi en hit@1. Un morceau de 30 mots coupe souvent la phrase qui contient la réponse de celle qui contient les mots de la question.

Une question ratée : quel morceau la recherche a-t-elle rendu à la place, et pourquoi selon vous ?

« Le moteur de la presse est brûlant, faut-il l'arrêter ? » (attendu : `procedure_surchauffe.md`, réponse 85 °C), avec l'index par défaut :

```
0.595  rapport_incident_2024_03.md      # Rapport d'incident : presse 3, mars 2024 ## Faits Le 12 mars, la pre...
0.585  notice_compresseur.md            d'air supérieure à 100 °C déclenche l'arrêt automatique : vérifier le ...
0.558  notice_convoyeur.md              glissé. Si le moteur ne tourne pas, vérifier d'abord l'arrêt d'urgence...
```

La question contient « presse », « moteur » et « arrêter », qui se retrouvent dans le rapport d'incident de la presse 3 et dans les notices ; le mot « brûlant » n'apparaît pas dans la procédure, qui parle de « surchauffe » et de « température ». Le petit modèle d'embedding rapproche les textes qui partagent le sujet (une presse, un moteur) plus que ceux qui partagent le sens précis (trop chaud).

## 4. Décision : l'ADR 007 « taille des morceaux »

Décision retenue d'après les mesures : garder 60 mots avec 15 de chevauchement, ou passer à 150 mots. 150 mots donne le meilleur hit@1 et le même hit@3 que 60, avec moins de morceaux et un index plus rapide à construire (11 s contre 14 s), mais des morceaux plus longs à donner au LLM. Je retiens 150 mots, chevauchement 30, tant que le corpus reste de petites notices.

## 5. Questions de compréhension

1. Pourquoi `extraire_incident` reçoit-elle le LLM en paramètre ? Que se passerait-il dans la CI de GitHub sinon ?
   Pour que les tests lui passent un faux LLM qui rend une réponse écrite d'avance (valide, puis invalide), immédiatement et toujours la même. Sinon, chaque test appellerait Ollama : sur la machine de GitHub il n'y a ni serveur Ollama ni modèle, les tests échoueraient par erreur de connexion, et même en local ils seraient lents (5 à 11 s par appel) et pas reproductibles.
2. Votre test `test_une_reponse_invalide_est_renvoyee_une_fois_avec_l_erreur` passe. Prouve-t-il que le vrai modèle corrige ses erreurs ?
   Non. Il prouve que notre code renvoie la consigne avec le message d'erreur et accepte la deuxième réponse si elle est bonne ; c'est le faux LLM du test qui « se corrige ». Le vrai modèle peut répéter la même erreur, et alors `extraire_incident` lève `ValueError`.
3. Pourquoi faut-il le même modèle d'embedding pour l'index et pour les questions ?
   Chaque modèle place les textes dans son propre espace : ses 1024 nombres n'ont de sens que comparés à d'autres vecteurs du même modèle. Un vecteur de question calculé par un autre modèle (ou une autre taille) n'est pas comparable : le cosinus serait sans signification, ou le calcul impossible si les tailles diffèrent.
4. Un score de 0,40 entre une question et un morceau : est-ce une bonne correspondance ?
   Pas en soi : le score n'a de sens que comparé aux autres. Ici les bons morceaux sont autour de 0,6 à 0,7 (0,671 pour la procédure vibration), et le morceau raté ci-dessus avait 0,595. Un 0,40 serait faible dans ce corpus ; ce qui compte, c'est le classement, mesuré par hit@k.

## 6. Le rendu Git

Pas de pull request : le groupe pousse directement sur la branche `TP` de https://github.com/Yasser-Hadli/Applications-Intelligentes, dossier `TP/TP8/BENHAYOUN_SADAFI_Mohamed` (`llm.py`, `index.py`, ce compte rendu), commit « TP8 - Ajout du rendu de Mohamed Benhayoun Sadafi », tag `tp8`. Les 73 tests passent en local (`73 passed`) et `ruff check maintai tests` ne trouve rien.

## 7. Ce qui reste flou

Comment choisir la taille des morceaux quand le corpus mélange des notices courtes et de longs manuels : une seule taille pour tout, ou une taille par type de document ?

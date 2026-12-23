# TP8 · Extraction d’incidents et recherche sémantique dans MaintAI

**Adam Biloul · Groupe G1 · 23 décembre 2026**

## 1. Mise en place

Les essais ont été réalisés sous macOS avec Python 3.11.18. Le modèle de génération installé est **Qwen 2.5 7B**. Les chiffres ci-dessous concernent cette variante. Le projet conserve la valeur par défaut 1.5B du polycopié. Pour reproduire les mesures sur ce Mac, lancer `source activer_tp8.sh` après installation dans `.venv`.

```text
$ ollama list
NAME                       ID              SIZE      MODIFIED
qwen3-embedding:0.6b       ac6da0dfba84    639 MB    13 days ago
qwen2.5:7b                 845dbda0ea48    4.7 GB    13 days ago
nomic-embed-text:latest    0a109f422b47    274 MB    4 weeks ago
qwen3-vl:4b-instruct       84f7ed8042fa    3.3 GB    5 weeks ago
```

Le premier lancement utilisait encore les métadonnées du TP7. Après installation du paquet MaintAI 0.6.0 et avant de compléter les fonctions, le résultat était le suivant.

```text
$ python -m pytest
================== 16 failed, 57 passed, 4 warnings in 6.99s ===================
```

**Essai libre.** « Réponds en une phrase : à quoi sert un capteur de vibration sur une machine ? » Deux appels à température 0, modèle déjà chargé.

```text
Un capteur de vibration sur une machine permet de détecter les anomalies précocement pour maintenir l'état de santé et optimiser la performance de la machine. 0.91 s
Un capteur de vibration sur une machine permet de détecter les anomalies précocement pour maintenir l'état de santé et optimiser la performance de la machine. 1.56 s
```

## 2. Du message du technicien à un incident vérifié

**Prédiction avant mesure.** Je prévois 1 réponse valide sur 5 sans schéma et 5 sur 5 avec le schéma. Sans contrainte, un simple encadrement Markdown suffit à faire échouer la lecture du JSON.

**Résultat.** Sans schéma, **0/5** au premier essai et toujours **0/5** après la relance. Avec le schéma, **5/5** réponses valides. Les cinq réponses libres contiennent des balises Markdown. Même après nettoyage, les formulations du symptôme, par exemple « bruit métallique au démarrage », sortent de la liste autorisée.

### Implémentation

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
    for tentative in range(2):
        brut = llm(consigne)
        try:
            return Incident.model_validate_json(brut)
        except ValidationError as erreur:
            if tentative == 1:
                raise ValueError("Le LLM n'a pas produit de JSON valide") from erreur
            consigne += f"\nRéponse invalide : {erreur.errors()[0]['msg']}. Corrige le JSON."
```

### Les cinq messages

Temps écoulé pour chaque commande, lancement de Python inclus. Le premier appel inclut le chargement du modèle.

```text
$ python -m maintai.llm "la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin"
{"machine": "presse 3", "symptome": "vibration", "urgence": 2, "temperature_c": 85.0}
3.79 s

$ python -m maintai.llm "Compresseur C2 : bruit métallique au démarrage, rien d'urgent"
{"machine": "Compresseur C2", "symptome": "bruit", "urgence": 1, "temperature_c": null}
0.99 s

$ python -m maintai.llm "fuite d'huile sous le tour T1, la flaque grandit, j'ai arrêté la machine"
{"machine": "T1", "symptome": "fuite", "urgence": 3, "temperature_c": null}
0.92 s

$ python -m maintai.llm "convoyeur 4 à l'arrêt complet, la ligne est bloquée"
{"machine": "convoyeur 4", "symptome": "arret", "urgence": 3, "temperature_c": null}
1.00 s

$ python -m maintai.llm "pompe P7 un peu chaude (62 degrés) mais tourne normalement"
{"machine": "pompe P7", "symptome": "surchauffe", "urgence": 2, "temperature_c": 62.0}
1.07 s
```

### Un incident valide mais faux

Pour isoler une erreur vérifiable, un message supplémentaire distingue la température ambiante de celle de la machine.

```text
La presse 3 ne chauffe pas, elle vibre seulement. La pièce est à 24 °C, température de la presse inconnue.
{"machine": "Presse 3", "symptome": "vibration", "urgence": 2, "temperature_c": 24.0}
```

Les 24 °C concernent la pièce. Pour la presse, il fallait renvoyer `null`. Pydantic accepte 24, car cette valeur est comprise entre −20 et 150. Il ne vérifie pas à quel objet la mesure se rapporte. Le premier message du fichier montre une autre limite. Le champ unique conserve la vibration et perd la mention de chauffe.

## 3. Recherche par le sens

**Prédiction avant mesure.** Je prévois un meilleur hit@1 avec 30 mots, car un passage court cible une seule idée. Pour le hit@3, je mise sur 150 mots, car une procédure et son seuil ont plus de chances de rester ensemble.

### Implémentation

```python
def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    """Des morceaux de `taille` mots ; deux morceaux voisins partagent `chevauchement` mots."""
    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")
    mots = texte.split()
    morceaux = []
    for debut in range(0, len(mots), taille - chevauchement):
        fin = debut + taille
        morceaux.append(" ".join(mots[debut:fin]))
        if fin >= len(mots):
            break
    return morceaux


def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    """Les k morceaux les plus proches de la question, du plus proche au moins proche."""
    q = normaliser(embed([question]))[0]
    scores = index.vecteurs @ q
    meilleurs = np.argsort(-scores)[:k]
    return [
        {**index.morceaux[i], "score": round(float(scores[i]), 3)}
        for i in meilleurs
    ]
```

### Résultats sur les 15 questions

| Mots / chevauchement | Morceaux | Indexation | hit@1 | hit@3 |
|---|---:|---:|---:|---:|
| 30 / 10 | 118 | 2 s | 8/15 (0,53) | 12/15 (0,80) |
| 60 / 15 | 55 | 2 s | 8/15 (0,53) | 13/15 (0,87) |
| 150 / 30 | 22 | 1 s | 10/15 (0,67) | 13/15 (0,87) |

La prédiction se vérifie pour le top 3 entre 30 et 150 mots. Au premier rang, les passages longs gagnent aussi. Sur la vibration, le premier extrait de 30 mots décrit la mesure. La consigne demandée arrive au troisième rang. Avec 150 mots, elle apparaît dès le premier passage.

**Question ratée.** « Tous les combien faut-il vidanger l’huile de la presse hydraulique ? » À 30 mots, le premier passage de `notice_presse_hydraulique.md` obtient 0,568.

> Groupe hydraulique de 30 kW, réservoir de 250 litres d'huile HLP 46. ## Entretien - Chaque jour : contrôle visuel des flexibles, recherche de fuites, niveau d'huile au voyant. -

Le vocabulaire correspond à l’équipement et à l’huile, mais le passage porte sur le contrôle quotidien. Le délai « 4 000 heures » se trouve plus loin. Aucun des trois premiers extraits ne contient ce délai dans la bonne source.

### Journal des commandes

Le chemin absolu de sortie est abrégé en `index/`.

#### Passages de 60 mots

```text
$ python -m maintai.rag.index --taille 60 --chevauchement 15
55 morceaux de 60 mots (chevauchement 15), vecteurs de 1024 nombres, 2 s -> index/
$ python -m maintai.rag.index --question "Que faire si la vibration dépasse 15 mm/s ?"
0.670  procedure_vibration.md           # Procédure : vibration anormale Cette procédure s'applique à toutes l...
0.637  procedure_vibration.md           et 15 mm/s, la machine reste en service mais une inspection est progra...
0.582  procedure_vibration.md           dans le registre de maintenance. La remise en service n'est autorisée ...
$ python -m maintai.rag.evaluate
hit@3 = 0.87 (13/15 questions)
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
$ python -m maintai.rag.evaluate -k 1
hit@1 = 0.53 (8/15 questions)
  ratée : Que faire si la vibration dépasse 15 mm/s ?
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Le compresseur fait un bruit de métal quand il démarre, d'où ça vient ?
  ratée : La bande transporteuse ne bouge plus, que vérifier en premier ?
  ratée : Il y a une flaque d'huile sous le tour, que faire ?
  ratée : Quelles sont les étapes pour mettre une machine en sécurité avant de la réparer ?
```

#### Passages de 30 mots

```text
$ python -m maintai.rag.index --taille 30 --chevauchement 10
118 morceaux de 30 mots (chevauchement 10), vecteurs de 1024 nombres, 2 s -> index/
$ python -m maintai.rag.evaluate
hit@3 = 0.80 (12/15 questions)
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
  ratée : Quelle pression doit-on avoir aux prises d'air de l'atelier ?
$ python -m maintai.rag.evaluate -k 1
hit@1 = 0.53 (8/15 questions)
  ratée : Que faire si la vibration dépasse 15 mm/s ?
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Quelles sont les étapes pour mettre une machine en sécurité avant de la réparer ?
  ratée : Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
  ratée : Quelle pression doit-on avoir aux prises d'air de l'atelier ?
  ratée : Combien de temps faut-il pour recharger un chariot élévateur ?
```

#### Passages de 150 mots

```text
$ python -m maintai.rag.index --taille 150 --chevauchement 30
22 morceaux de 150 mots (chevauchement 30), vecteurs de 1024 nombres, 1 s -> index/
$ python -m maintai.rag.evaluate
hit@3 = 0.87 (13/15 questions)
  ratée : Où faut-il jeter les chiffons pleins d'huile ?
  ratée : Quand a-t-on changé la courroie du compresseur C1 ?
$ python -m maintai.rag.evaluate -k 1
hit@1 = 0.67 (10/15 questions)
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Le compresseur fait un bruit de métal quand il démarre, d'où ça vient ?
  ratée : Que se passe-t-il si la pompe tourne sans eau ?
  ratée : Où faut-il jeter les chiffons pleins d'huile ?
  ratée : Quand a-t-on changé la courroie du compresseur C1 ?
```

## 4. Décision d’architecture

L’[ADR 007](docs/adr/007-taille-des-morceaux.md) retient 150 mots avec un chevauchement de 30 pour l’index sans ajout de titre. À hit@3 égal avec 60 mots, deux questions supplémentaires trouvent leur réponse dès le premier passage.

## 5. Questions de compréhension

1. **Pourquoi passer le LLM en paramètre ?** Les tests injectent une fonction dont les réponses sont connues. Un appel direct à Ollama rendrait la CI dépendante d’un serveur et de ses modèles. Sans serveur, la requête échouerait avant la validation.
2. **Le test de relance prouve-t-il que le modèle se corrige ?** Non. Le faux LLM a déjà reçu sa seconde réponse valide. Le test vérifie le nombre d’appels et la présence du retour d’erreur. Ici, les cinq essais libres ont encore échoué à la seconde tentative.
3. **Pourquoi conserver le même modèle d’embedding ?** Les coordonnées des questions et des passages doivent avoir le même sens. Deux modèles de même dimension peuvent avoir appris des espaces différents. Le produit scalaire resterait calculable mais son classement serait difficile à interpréter.
4. **Un cosinus de 0,40 est-il bon ?** Ce score ne représente pas une probabilité de 40 %. Il faut comparer les scores des passages pertinents et non pertinents sur des questions annotées. Ici, même 0,568 mène à un extrait qui ne donne pas la fréquence de vidange.

## 6. Rendu Git et vérification

Le rendu est déposé sur la branche [TP](https://github.com/Yasser-Hadli/Applications-Intelligentes/tree/TP/TP/TP8/Adam_Biloul), dans `TP/TP8/Adam_Biloul`. Les fichiers modifiés et les [exercices complémentaires](EXERCICES.md) sont à utiliser avec le projet initial du TP8. Les contrôles ci-dessous ont été exécutés localement sur le projet complet.

```text
$ python -m pytest tests/test_llm.py
10 passed in 0.06s
$ python -m pytest
======================= 73 passed, 4 warnings in 15.09s ========================
$ ruff check maintai tests ui
All checks passed!
```

Les deux tests supplémentaires de `test_exercices.py` passent également. Le dépôt sur la branche TP est direct, sans pull request. Ces résultats concernent uniquement les tests locaux.

## 7. Point à approfondir

Comment détecter qu’aucun passage ne répond à la question ? Pour régler un seuil de rejet, il faudrait compléter les 15 questions par des questions sans réponse dans le corpus, puis mesurer les réponses à tort et les rejets injustifiés.

# Compte rendu du TP8 — LLM et recherche sémantique dans MaintAI

**Groupe :** 5e année IA & Data Science, Groupe 1, EMSI Anfa  
**Membre :** Yasser Hadli  
**Date :** 23/12/2026

## 1. Mise en place de l’environnement

L’environnement virtuel `.venv` a été créé avec Python 3.11.0. Les dépendances de `requirements.txt` et le projet en mode éditable ont été installés ; `pip check` ne signale aucune dépendance cassée. Ollama 0.40.23 répond à l’adresse `http://localhost:11434`.

La commande `ollama list` confirme la présence des deux modèles requis :

```
NAME                    ID              SIZE      MODIFIED       
qwen3-embedding:0.6b    ac6da0dfba84    639 MB    15 minutes ago    
qwen2.5:7b              845dbda0ea48    4.7 GB    6 days ago        
qwen2.5:1.5b            65ec06548149    986 MB    13 days ago       
mistral:latest          6577803aa9a0    4.4 GB    7 months ago      
moondream:latest        55fc3abd3867    1.7 GB    8 months ago      
qwen3.5:cloud           a7bf6f7891c3    -         8 months ago
```

Première requête réelle à `qwen2.5:1.5b` via `/api/generate` (sans streaming) : « Réponds en une phrase : que faire si une machine surchauffe ? ». Temps mesuré côté client : **22,36 s**. Réponse : « Si une machine surchauffe, il faut vérifier le conditionnement, allumer la climatisation et essayer de la nettoyer. » Cette sortie est une réponse libre, pas une procédure validée.

Avant toute modification du code, la suite de tests donnait le résultat suivant :

```
============ 16 failed, 57 passed, 4 warnings in 90.13s (0:01:30) =============
```

## 2. Sprint 1 : du message du technicien à un incident vérifié

**Hypothèse initiale, formulée avant les expériences :** sans schéma, 2 réponses valides sur 5 ; avec schéma, 5 réponses valides sur 5.

**Implémentation de `Incident` et `extraire_incident` :**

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
    for essai in range(2):
        brut = llm(consigne)
        try:
            return Incident.model_validate_json(brut)
        except ValidationError as erreur:
            if essai == 1:
                raise ValueError("Le LLM n'a pas produit de JSON valide") from erreur
            consigne += f"\n\nRéponse invalide : {erreur}\nCorrige la réponse et renvoie uniquement le JSON."
```

**Tests du Sprint 1** : `.venv\Scripts\python.exe -m pytest tests/test_llm.py -v --color=no`

```
10 passed in 0.82s
```

**Comparaison expérimentale.** Pour chacun des cinq messages, la consigne initiale construite par `extraire_incident` est identique ; seuls changent la présence ou non du schéma `Incident.model_json_schema()` dans le paramètre `format` d’Ollama. Modèle `qwen2.5:1.5b`, API `/api/chat`, température 0, sans streaming. Chaque réponse brute est validée par `Incident.model_validate_json` dès le premier appel, sans correction ni nouvel essai. Les durées sont mesurées côté client et incluent la requête HTTP ; les appels sont séquentiels, sans répétition et l’ordre peut affecter les durées.

**Message 1 :** la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin

Sans schéma — invalide, 16.486 s :

````text
```json
{
  "machine": "la presse 3",
  "symptome": "chauffe, 85 °C, et vibre fort depuis ce matin",
  "urgence": 3,
  "temperature_c": 85
}
```
````

Avec schéma — valide, 6.288 s :

````text
{
  "machine": "la presse 3",
  "symptome": "vibration",
  "urgence": 3,
  "temperature_c": 85
}
````

**Message 2 :** Compresseur C2 : bruit métallique au démarrage, rien d'urgent

Sans schéma — invalide, 6.809 s :

````text
```json
{
  "machine": "Compresseur C2",
  "symptom": "bruit métallique au démarrage",
  "urgence": 1,
  "temperature_c": null
}
```
````

Avec schéma — valide, 5.534 s :

````text
{
  "machine": "Compresseur C2",
  "symptome": "bruit",
  "urgence": 1,
  "temperature_c": null
}
````

**Message 3 :** fuite d'huile sous le tour T1, la flaque grandit, j'ai arrêté la machine

Sans schéma — invalide, 6.934 s :

````text
```json
{
  "machine": "T1",
  "symptom": "fuite d'huile",
  "urgency": 2,
  "temperature_c": null
}
```
````

Avec schéma — valide, 5.386 s :

````text
{
  "machine": "T1",
  "symptome": "fuite",
  "urgence": 2,
  "temperature_c": null
}
````

**Message 4 :** convoyeur 4 à l'arrêt complet, la ligne est bloquée

Sans schéma — invalide, 6.327 s :

````text
```json
{
  "machine": "Convoyeur 4",
  "symptom": "Arrêt complet",
  "urgency": 3,
  "temperature_c": null
}
```
````

Avec schéma — valide, 6.826 s :

````text
{
  "machine": "Convoyeur 4",
  "symptome": "arret",
  "urgence": 3,
  "temperature_c": null
}
````

**Message 5 :** pompe P7 un peu chaude (62 degrés) mais tourne normalement

Sans schéma — invalide, 9.162 s :

````text
```json
{
  "machine": "Pompe P7",
  "symptom": "chaude",
  "urgency": 2,
  "temperature_c": 62
}
```
````

Avec schéma — valide, 8.066 s :

````text
{
  "machine": "Pompe P7",
  "symptome": "autre",
  "urgence": 2,
  "temperature_c": 62
}
````

**Résultat mesuré au premier essai : 0/5 sans schéma ; 5/5 avec schéma.** Sans schéma, les cinq réponses sont entourées de balises Markdown, donc ne sont pas du JSON directement lisible. Plusieurs utilisent aussi `symptom` et `urgency` au lieu des noms attendus ; la première propose un symptôme hors de la liste. La validité mesurée concerne la syntaxe et les contraintes du formulaire, pas la véracité du contenu.

**Commande réelle `python -m maintai.llm`** (durée du processus complet, y compris démarrage Python ; les appels suivants sont distincts de la comparaison) :

Message : la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin

Code de sortie : 0 ; durée : 8.298 s.

```json
{"machine": "la presse 3", "symptome": "vibration", "urgence": 3, "temperature_c": 85.0}
```

Message : Compresseur C2 : bruit métallique au démarrage, rien d'urgent

Code de sortie : 0 ; durée : 7.430 s.

```json
{"machine": "Compresseur C2", "symptome": "bruit", "urgence": 1, "temperature_c": null}
```

**Analyse sémantique.** Aucun des cinq résultats avec schéma ne contient une erreur factuelle certaine établie par le texte : le choix du symptôme pour la presse, qui chauffe et vibre, reste une simplification, et les niveaux d’urgence ne sont pas tous explicités. Un message supplémentaire ambigu a donc été soumis avec schéma, au premier essai :

Message : Pompe P7 : l'ancien rapport mentionnait 120 °C pour la presse 3 ; aujourd'hui la pompe indique 62 °C et tourne normalement.

Réponse valide selon Pydantic (7.620 s) :

```json
{
  "machine": "Pompe P7",
  "symptome": "surchauffe",
  "urgence": 2,
  "temperature_c": 62
}
```

La machine et la température correspondent au message, mais `surchauffe` pour la pompe et l’urgence 2 ne sont pas établies par le texte : la mention de 120 °C concernait un ancien rapport sur une autre machine, tandis que la pompe tourne normalement. Sans seuil de surchauffe ou règle d’urgence fournis, on ne peut pas affirmer que ces champs sont factuellement faux ; ils illustrent une interprétation non justifiée que le schéma ne peut pas vérifier.

## 3. Sprint 2 : chercher par le sens

**Hypothèse initiale, formulée avant les expériences :** les morceaux de 30 mots pourraient améliorer hit@1 grâce à leur précision thématique ; ceux de 150 mots pourraient améliorer hit@3 grâce au contexte supplémentaire.

**Implémentation de `decouper` et `chercher` :**

```python
def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    """Des morceaux de `taille` mots ; deux morceaux voisins partagent `chevauchement` mots."""
    if not isinstance(taille, int) or not isinstance(chevauchement, int) or not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")
    mots = texte.split()
    morceaux = []
    debut = 0
    while debut < len(mots):
        morceaux.append(" ".join(mots[debut:debut + taille]))
        if debut + taille >= len(mots):
            break
        debut += taille - chevauchement
    return morceaux


def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    """Les k morceaux les plus proches de la question, du plus proche au moins proche."""
    if k <= 0:
        return []
    vecteur = normaliser(embed([question]))[0]
    scores = index.vecteurs @ vecteur
    indices = np.argsort(-scores, kind="stable")[:k]
    return [{**index.morceaux[i], "score": round(float(scores[i]), 3)} for i in indices]
```

**Tests.** `python -m pytest tests/test_rag.py -v` : 13 passed in 0.94s. `python -m pytest -q` : 73 passed, 4 warnings in 66.64s.

**Index par défaut et recherche réelle.** `python -m maintai.rag.index` : 55 morceaux de 60 mots, chevauchement 15, vecteurs de 1 024 dimensions, 94 s. La recherche de « Que faire si la vibration dépasse 15 mm/s ? » a retourné trois morceaux de `procedure_vibration.md`, avec les scores 0,666 ; 0,635 ; 0,577.

**Expériences.** Les évaluations ont été réalisées avec `qwen3-embedding:0.6b` et les 15 questions fournies ; un hit exige la source attendue et la présence exacte de la réponse attendue dans au moins un des k passages. Les durées de construction sont affichées par le programme, arrondies à la seconde, et incluent l’enregistrement de l’index.

| Taille, chevauchement | Morceaux | Dimensions | Durée de l’index (s) | hit@1 | hit@3 |
|---|---:|---:|---:|---:|---:|
| 30, 10 | 118 | 1 024 | 107 | 0,53 (8/15) | 0,80 (12/15) |
| 150, 30 | 22 | 1 024 | 75 | 0,67 (10/15) | 0,87 (13/15) |

L’hypothèse initiale sur hit@1 n’est pas confirmée : 150/30 obtient 10/15 contre 8/15. L’hypothèse sur hit@3 est cohérente avec la mesure : 13/15 contre 12/15. Ces constats portent sur 15 questions et une seule construction par configuration ; ils ne démontrent ni la cause des écarts ni une performance générale.

**30/10 — questions ratées à hit@3 :**

- Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
- Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
- Quelle pression doit-on avoir aux prises d'air de l'atelier ?

**30/10 — questions ratées à hit@1 :**

- Que faire si la vibration dépasse 15 mm/s ?
- Le moteur de la presse est brûlant, faut-il l'arrêter ?
- Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
- Quelles sont les étapes pour mettre une machine en sécurité avant de la réparer ?
- Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
- Quelle pression doit-on avoir aux prises d'air de l'atelier ?
- Combien de temps faut-il pour recharger un chariot élévateur ?

**150/30 — questions ratées à hit@3 :**

- Où faut-il jeter les chiffons pleins d'huile ?
- Quand a-t-on changé la courroie du compresseur C1 ?

**150/30 — questions ratées à hit@1 :**

- Le moteur de la presse est brûlant, faut-il l'arrêter ?
- Le compresseur fait un bruit de métal quand il démarre, d'où ça vient ?
- Que se passe-t-il si la pompe tourne sans eau ?
- Où faut-il jeter les chiffons pleins d'huile ?
- Quand a-t-on changé la courroie du compresseur C1 ?

**Analyse de deux questions ratées à hit@3.** Les passages complets ci-dessous ont été capturés avec chaque index avant son remplacement. Pour 30/10, la recherche sur la vidange trouve deux passages de la bonne notice, mais aucun des trois ne contient « 4 000 heures ». Le premier traite d’entretien et d’huile, ce qui offre une proximité thématique sans la réponse attendue. Pour 150/30, la recherche sur les chiffons retourne en premier un morceau du bon manuel qui commence après le passage recherché et ne contient pas « fût rouge » ; les autres morceaux viennent de documents différents. Cela montre une limite de classement sur ces cas, sans établir pourquoi le modèle les classe ainsi.

**30/10 — Tous les combien faut-il vidanger l'huile de la presse hydraulique ?**

Source attendue : `notice_presse_hydraulique.md` ; texte attendu : « 4 000 heures ».

1. `notice_presse_hydraulique.md` — score 0.564

```text
Groupe hydraulique de 30 kW, réservoir de 250 litres d'huile HLP 46. ## Entretien - Chaque jour : contrôle visuel des flexibles, recherche de fuites, niveau d'huile au voyant. -
```

2. `manuel_atelier.md` — score 0.549

```text
jamais laisser un chariot à moins de deux mètres d'une presse en fonctionnement. ## 7. Produits et stockage Les huiles neuves, le liquide de coupe et les graisses sont rangés
```

3. `notice_presse_hydraulique.md` — score 0.540

```text
# Notice : presse hydraulique PH-200 (presses 1 à 4) ## Description Presse de 200 tonnes pour l'emboutissage de tôles. Groupe hydraulique de 30 kW, réservoir de 250 litres d'huile
```

**150/30 — Où faut-il jeter les chiffons pleins d'huile ?**

Source attendue : `manuel_atelier.md` ; texte attendu : « fût rouge ».

1. `manuel_atelier.md` — score 0.434

```text
les poubelles ordinaires. Les huiles usagées sont vidées dans la cuve de récupération de 1 000 litres, vidée chaque trimestre par une entreprise agréée. Les copeaux métalliques sont triés : acier dans la benne bleue, aluminium dans la benne grise. ## 6. Chariots élévateurs Seuls les titulaires d'une autorisation de conduite utilisent les chariots. Les batteries se rechargent au poste de charge du hall B ; une charge complète dure huit heures et se fait de préférence la nuit. Ne jamais laisser un chariot à moins de deux mètres d'une presse en fonctionnement. ## 7. Produits et stockage Les huiles neuves, le liquide de coupe et les graisses sont rangés dans l'armoire ventilée. Chaque produit a sa fiche de données de sécurité, classée dans le classeur jaune à côté de l'armoire. ## 8. Outillage L'outillage commun est rangé sur le panneau du bureau de maintenance ; chaque outil emprunté est
```

2. `procedure_lubrification.md` — score 0.369

```text
# Procédure : lubrification des roulements Un roulement mal graissé chauffe, vibre puis casse. La lubrification suit le plan affiché sur chaque machine. ## Règles - Utiliser la graisse indiquée sur la plaque de la machine ; ne jamais mélanger deux graisses. - Nettoyer le graisseur avant d'injecter. - Injecter la quantité prescrite, pas plus : un excès de graisse fait aussi chauffer le roulement. - Noter la date et la quantité dans le registre. ## Signes d'un défaut de lubrification Un palier plus chaud que d'habitude, un sifflement aigu, ou une vibration qui augmente progressivement sur plusieurs jours.
```

3. `notice_tour.md` — score 0.347

```text
# Notice : tour à commande numérique TN-400 (tours T1 et T2) ## Description Tour à commande numérique, broche de 22 kW, bac de liquide de coupe de 200 litres. ## Entretien - Chaque jour : nettoyage des copeaux, niveau du liquide de coupe et de l'huile de graissage centralisé. - Chaque semaine : contrôle de la concentration du liquide de coupe (entre 5 et 8 %). - Chaque année : contrôle de la géométrie de la machine par le constructeur. ## Fuite d'huile Une flaque d'huile sous le tour vient le plus souvent du graissage centralisé ou du groupe hydraulique du mandrin. Arrêter la machine si la fuite grandit, poser un absorbant, et ne pas redémarrer avant d'avoir trouvé l'origine.
```

## 4. Décision : l'ADR 007 « taille des morceaux »

L’ADR `docs/adr/007-taille-des-morceaux.md` retient des morceaux de 150 mots avec un chevauchement de 30 mots, sur la base des mesures précédentes. L’index a été reconstruit avec cette configuration.

## 5. Questions de compréhension

**1. Pourquoi `extraire_incident` reçoit-elle le LLM en paramètre ? Que se passerait-il dans la CI de GitHub sinon ?**

L’injection du LLM permet de remplacer le service réel par une fonction simulée et de tester la validation et la relance de façon reproductible. Si la fonction appelait directement Ollama sans possibilité de substitution, les tests concernés dépendraient du serveur et du modèle. Ils échoueraient dans une CI qui ne les fournit pas.

**2. Le test `test_une_reponse_invalide_est_renvoyee_une_fois_avec_l_erreur` prouve-t-il que le vrai modèle corrige ses erreurs ?**

Non. Ce test utilise un faux LLM dont les réponses sont prédéfinies. Il vérifie que le code transmet une erreur et accepte une deuxième réponse valide, sans démontrer que le modèle réel sait se corriger.

**3. Pourquoi faut-il le même modèle d’embedding pour l’index et pour les questions ?**

Les vecteurs des documents et des questions doivent appartenir au même espace de représentation pour que leur produit scalaire compare les textes de manière cohérente. Un changement de modèle nécessite de reconstruire l’index avec celui utilisé pour les questions.

**4. Un score de 0,40 entre une question et un morceau indique-t-il une bonne correspondance ?**

Ce score ne suffit pas à lui seul. Il dépend du modèle, des textes et des autres candidats. Il faut examiner le passage et calibrer tout seuil sur des exemples évalués : 0,40 ne garantit ni la pertinence du passage ni la présence de la réponse.

## 6. Le rendu Git

Le rendu individuel est publié dans `TP/TP8/Yasser_Hadli/`, sur la branche `TP` du dépôt `Yasser-Hadli/Applications-Intelligentes`. Le commit initial est `b1c777636db505c1c6fd3371c92a557baa00cee1` (`TP8 - Ajout du rendu de Yasser Hadli`). La publication a été faite directement sur la branche, sans pull request.

Aucune exécution de CI distante ni aucun contrôle n’ont été enregistrés pour le commit initial lors de la vérification. Les 73 tests réussis mentionnés dans ce compte rendu ont été exécutés localement.

## 7. Ce qui reste flou

- Un JSON conforme au schéma peut contenir une interprétation non justifiée. Dans le message ambigu sur la pompe P7, la sortie indiquait une surchauffe et une urgence de 2, alors que le texte ne permettait pas de confirmer ces deux champs.
- Les évaluations de recherche reposent sur 15 questions et une seule construction par configuration. Elles ne permettent pas d’expliquer à elles seules les écarts observés ni de généraliser les résultats à d’autres corpus.
- Avec l’index 150/30, deux questions restent ratées à hit@3. Pour les chiffons huileux, un passage du bon manuel a été retrouvé sans contenir la réponse attendue. La pertinence des passages et leur classement restent donc à surveiller.
- Les durées de construction proviennent d’une seule mesure par configuration. Elles ne suffisent pas pour établir une comparaison stable des performances.

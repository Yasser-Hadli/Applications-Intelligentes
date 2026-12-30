# Compte rendu · TP10 : MaintAI 1.0, mesuré, expliqué, documenté

**Groupe :** …  ·  **Membres :** …  ·  **Date :** …

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP10.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP10`)

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
27 failed, 106 passed, 4 warnings in 7.53s
```

## 2. Sprint 1 : mesurer, puis choisir le seuil par le coût

**Prédiction.** Avec une panne ratée à 10 000 DH et une fausse alerte à 1 500 DH, le seuil le moins cher sera-t-il plus haut ou plus bas que 0,3 ? Pourquoi ?

La prédiction initiale n'a pas été consignée avant l'exécution. Après analyse, un seuil inférieur à 0,3 est cohérent car une panne ratée coûte beaucoup plus cher qu'une fausse alerte.

Vos fonctions `matrice_confusion`, `metriques`, `cout`, `meilleur_seuil` et `seuil_theorique` :

```python
def matrice_confusion(y_vrai, proba, seuil: float) -> dict:
    """Les quatre cases : vrais positifs, faux positifs, faux négatifs, vrais négatifs."""
    # TP10 · sprint 1 : une alerte, c'est p >= seuil.
    #   alerte et panne (y == 1) : vp ; alerte sans panne : fp ; pas d'alerte mais panne : fn ; sinon : vn
    #   rendre {"vp": ..., "fp": ..., "fn": ..., "vn": ...}
    vp = fp = fn = vn = 0

    for y, p in zip(y_vrai, proba):
        if p >= seuil:
            if y == 1:
                vp += 1
            else:
                fp += 1
        else:
            if y == 1:
                fn += 1
            else:
                vn += 1

    return {"vp": vp, "fp": fp, "fn": fn, "vn": vn}


def metriques(m: dict) -> dict:
    """Rappel, précision et F1 à partir de la matrice ; 0 quand la division est impossible."""
    # TP10 · sprint 1 :
    #   rappel = vp / (vp + fn)        la part des pannes que le modèle voit
    #   précision = vp / (vp + fp)     la part des alertes qui sont de vraies pannes
    #   F1 = 2 × rappel × précision / (rappel + précision)
    #   0.0 quand le dénominateur vaut 0 ; chaque valeur arrondie à 3 chiffres
    vp = m["vp"]
    fp = m["fp"]
    fn = m["fn"]

    rappel = vp / (vp + fn) if vp + fn else 0.0
    precision = vp / (vp + fp) if vp + fp else 0.0

    f1 = (
        2 * rappel * precision / (rappel + precision)
        if rappel + precision else 0.0
    )

    return {
        "rappel": round(rappel, 3),
        "precision": round(precision, 3),
        "f1": round(f1, 3)
    }


def cout(m: dict, cout_panne: float, cout_alerte: float) -> float:
    """Une panne ratée coûte cout_panne ; une fausse alerte coûte cout_alerte."""
    return m["fn"] * cout_panne + m["fp"] * cout_alerte


def meilleur_seuil(lignes: list[dict]) -> dict:
    """Le seuil de plus faible coût ; à coût égal, le plus haut (moins d'alertes)."""
    # TP10 · sprint 1 : min(lignes, key=...) avec une clé qui trie d'abord par coût, puis par seuil décroissant
    return min(lignes, key=lambda x: (x["cout"], -x["seuil"]))


def seuil_theorique(cout_panne: float, cout_alerte: float) -> float:
    """Le seuil qui minimise le coût si les probabilités du modèle sont justes (bien calibrées)."""
    # TP10 · sprint 1 : alerter vaut la peine quand p × cout_panne > (1 - p) × cout_alerte. Résolvez pour p.
    return cout_alerte / (cout_panne + cout_alerte)

```

Sortie de `python -m maintai.evaluation` :

```
seuil   VP   FP   FN   VN  rappel précision     F1   coût (DH)
  0.05  132  229    4  635   0.971     0.366  0.531     383,500
  0.10  125  163   11  701   0.919     0.434  0.590     354,500
  0.15  119  119   17  745   0.875     0.500  0.636     348,500  <- le moins cher
  0.20  114   96   22  768   0.838     0.543  0.659     364,000
  0.25  108   78   28  786   0.794     0.581  0.671     397,000
  0.30  102   62   34  802   0.750     0.622  0.680     433,000
  0.35   98   53   38  811   0.721     0.649  0.683     459,500
  0.40   93   47   43  817   0.684     0.664  0.674     500,500
  0.45   87   37   49  827   0.640     0.702  0.669     545,500
  0.50   78   28   58  836   0.574     0.736  0.645     622,000
  0.55   72   22   64  842   0.529     0.766  0.626     673,000
  0.60   65   18   71  846   0.478     0.783  0.594     737,000
  0.65   62   15   74  849   0.456     0.805  0.582     762,500
  0.70   55   10   81  854   0.404     0.846  0.547     825,000
  0.75   49    5   87  859   0.360     0.907  0.516     877,500
  0.80   37    4   99  860   0.272     0.902  0.418     996,000
  0.85   33    2  103  862   0.243     0.943  0.386   1,033,000
  0.90   22    1  114  863   0.162     0.957  0.277   1,141,500
  0.95   13    0  123  864   0.096     1.000  0.174   1,230,000
Seuil théorique : 0.130 ; seuil mesuré le moins cher : 0.15
Pour l'adopter : python -m maintai.train --threshold 0.15
```

| | Seuil 0,3 (avant) | Meilleur F1 | Le moins cher |
|---|---|---|---|
| seuil | 0,30 | 0,35 | 0,15 |
| rappel / précision | 0,750 / 0,622 | 0,721 / 0,649 | 0,875 / 0,500 |
| coût pour 1 000 relevés (DH) | 433 000 | 459 500 | 348 500 |

Pourquoi le seuil du meilleur F1 n'est-il pas le moins cher ?

Le F1-score recherche un équilibre entre la précision et le rappel sans prendre en compte les coûts économiques. Dans notre cas, une panne non détectée coûte 10 000 DH contre 1 500 DH pour une fausse alerte. Le seuil de 0,15 permet donc de réduire le coût total de 84 500 DH par rapport au seuil initial.

## 3. Sprint 2 : expliquer le modèle

**Prédiction avant exécution**

Après lecture de dataset.py, je pense que les vibrations
auront le plus d'influence sur la prédiction, suivies de la
température, de la charge et enfin des heures de fonctionnement.
Cette hypothèse repose sur les coefficients de la formule
du risque et les variations des différentes variables.


Sortie de `python -m maintai.explain` :

```
Coefficients (effet d'un écart-type sur le logit) : {'temperature_c': 1.37, 'vibration_mm_s': 2.164, 'load_pct': 1.248, 'runtime_hours': 0.718}
Importance par permutation (baisse de l'average precision) : {'temperature_c': 0.171, 'vibration_mm_s': 0.519, 'load_pct': 0.162, 'runtime_hours': 0.055}
Relevé : {'temperature_c': 72.5, 'vibration_mm_s': 6.1, 'load_pct': 85.0, 'runtime_hours': 15000}
  base (relevé moyen) : -3.728
  vibration_mm_s   +3.125
  temperature_c    +1.733
  load_pct         +1.313
  runtime_hours    +0.619
  logit = +3.062  ->  probabilité 0.9553
  le modèle donne : 0.9553
```

L'ordre des variables (coefficients, puis permutation) est-il le même ? Est-il celui que vous attendiez en lisant `maintai/dataset.py` ?

Les deux méthodes donnent le même classement :
vibrations, température, charge et heures de fonctionnement.
Ce résultat confirme notre hypothèse initiale.
Les vibrations possèdent le coefficient le plus élevé (2,164)
et la plus forte importance par permutation (0,519).
Elles représentent donc la variable la plus influente du modèle.

Vos fonctions `importance_globale`, `contributions` et la route `/v1/explain` :

```python
def importance_globale(model) -> dict:
    """Le coefficient de chaque variable standardisée : l'effet d'un écart-type sur le logit."""
    # TP10 · sprint 2 : le classifieur est model.named_steps["clf"] ; ses coefficients sont dans clf.coef_[0],
    #   dans l'ordre de FEATURES. Rendre {variable: coefficient arrondi à 3 chiffres}.
    clf = model.named_steps["clf"]
    coefficients = clf.coef_[0]

    return {
        variable: round(float(coef), 3)
        for variable, coef in zip(FEATURES, coefficients)
    }


def contributions(model, releve: dict) -> dict:
    """Valeurs SHAP exactes d'un relevé, sur l'échelle du logit."""
    # TP10 · sprint 2 :
    #   1. z : le relevé standardisé, model.named_steps["scale"].transform(pd.DataFrame([releve])[FEATURES])[0]
    #   2. la contribution de chaque variable : son coefficient × sa valeur standardisée
    #   3. base = clf.intercept_[0] ; logit = base + somme des contributions ; probabilité = 1 / (1 + e^(-logit))
    #   4. rendre {"base": ..., "contributions": {...}, "logit": ..., "probabilite": ...}
    #      contributions triées de la plus forte à la plus faible en valeur absolue ;
    #      base, contributions et logit arrondis à 3 chiffres, probabilité à 4
    clf = model.named_steps["clf"]
    scale = model.named_steps["scale"]

    X = pd.DataFrame([releve])[FEATURES]
    z = scale.transform(X)[0]

    valeurs = {
        variable: float(coef * valeur)
        for variable, coef, valeur
        in zip(FEATURES, clf.coef_[0], z)
    }

    base = float(clf.intercept_[0])
    logit = base + sum(valeurs.values())
    probabilite = 1 / (1 + math.exp(-logit))

    valeurs_triees = sorted(
        valeurs.items(),
        key=lambda x: abs(x[1]),
        reverse=True
    )

    return {
        "base": round(base, 3),
        "contributions": {
            k: round(v, 3) for k, v in valeurs_triees
        },
        "logit": round(logit, 3),
        "probabilite": round(probabilite, 4)
    }


@router.post("/explain", response_model=ExplicationOut)
def explain(reading: SensorReading) -> ExplicationOut:
    """TP10 : la probabilité, et ce que chaque variable y a contribué."""
    # Comme /v1/predict : 503 si le modèle n'est pas chargé (state["predictor"] vaut None).
    # Sinon : contributions(predictor.model, reading.model_dump()), rendue dans un ExplicationOut.
    predictor = state.get("predictor")

    if predictor is None:
        raise HTTPException(
            status_code=503,
            detail="Modèle non chargé"
        )

    resultat = contributions(
        predictor.model,
        reading.model_dump()
    )

    return ExplicationOut(**resultat)

```

Un relevé de votre choix envoyé à `/v1/explain` (dans `/docs`), et ce que vous diriez au chef d'équipe en une phrase :

```
POST /v1/explain

{
    "temperature_c": 72.5,
    "vibration_mm_s": 6.1,
    "load_pct": 85,
    "runtime_hours": 15000
}

HTTP 200 OK
Probabilité de panne : 0.9553
Base : -3.728
Contributions calculées par maintai.explain :
Vibrations : +3.125
Température : +1.733
Charge : +1.313
Heures de fonctionnement : +0.619
```

Le modèle estime le risque de panne à 95,53 %,
principalement en raison des vibrations élevées et de la
température, je recommande donc un contrôle prioritaire
de cette machine.

## 4. Sprint 3 : tester le comportement, documenter, livrer

Vos tests de `tests/test_comportement.py` :

```python
(collez ici)
```

Classez les fichiers de `tests/` par niveau (un fichier peut apparaître deux fois) :

| Niveau | Fichiers |
|---|---|
| données (colonnes attendues, fichier refusé, découpage stratifié) | … |
| modèle (meilleur que la baseline, qualité minimale, direction, invariance, explications) | … |
| API (une requête HTTP, son code et sa réponse : 200, 401, 403, 422, 503) | … |
| client et interface (le client Python, l'application Streamlit) | … |
| RAG et LLM (recherche, réponses citées, injections, avec un faux LLM) | … |
| livraison (paquet, Docker, CI, fiche du modèle) | … |

La fiche `docs/model_card.md` est remplie (`tests/test_model_card.py` passe) : oui / non.

Le tag `v1.0.0` et l'image publiée sur `ghcr.io` (lien) :

…

## 5. Décision : l'ADR 009 « le seuil par le coût »

Copiez `docs/adr/000-modele.md` en `docs/adr/009-seuil-par-le-cout.md`. Les coûts retenus, le seuil choisi, ce qu'il coûte et ce qu'il change pour l'atelier (nombre d'alertes, pannes encore ratées).

## 6. Questions de compréhension

1. Le modèle a une exactitude de 0,864, exactement comme la méthode qui ne prédit jamais de panne. Est-il inutile ?
2. Un collègue propose le seuil 0,5 « parce que c'est le milieu ». Que lui répondez-vous, chiffres à l'appui ?
3. Pour ce modèle, base + contributions = logit. Pourquoi ce calcul exact ne marcherait-il pas tel quel pour une forêt aléatoire ?
4. Un test de comportement échoue après un nouvel entraînement, alors que tous les tests unitaires passent. Que s'est-il probablement passé ?

## 7. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?), tag :

…

## 8. Ce qui reste flou

…

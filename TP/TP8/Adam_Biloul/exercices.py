"""Expériences du TP8. Exécuter avec python exercices.py depuis la racine."""

import re
import time
from pathlib import Path

import httpx
from pydantic import BaseModel, Field

from maintai.config import get_settings
from maintai.llm import Incident, extraire_incident, ollama
from maintai.rag.evaluate import charger_questions, est_trouve
from maintai.rag.index import (
    Index,
    chercher,
    construire_index,
    normaliser,
    ollama_embed,
)

Symptome = Incident.model_fields["symptome"].annotation


def nettoyer(brut):
    bloc = re.fullmatch(
        r"```(?:json)?\s*(.*?)\s*```", brut.strip(), re.DOTALL | re.IGNORECASE
    )
    return bloc[1] if bloc else brut.strip()


def chercher_mots(question, morceaux, k):
    def mots(texte):
        return set(re.findall(r"[^\W\d_]{4,}", texte.lower()))

    termes = mots(question)
    return sorted(morceaux, key=lambda m: len(termes & mots(m["texte"])), reverse=True)[
        :k
    ]


def essais_llm():
    messages = Path("messages.txt").read_text().splitlines()
    consignes = []
    for message in messages:

        def capturer(consigne):
            consignes.append(consigne)
            return '{"machine":"test","symptome":"autre","urgence":1}'

        extraire_incident(message, capturer)
        brut = ollama(consignes[-1])
        try:
            Incident.model_validate_json(nettoyer(brut))
            print("OK", nettoyer(brut))
        except ValueError as exc:
            print("Refus", exc.errors()[0]["loc"], exc.errors()[0]["input"])

    s = get_settings()

    def envoyer(consigne, schema, temperature):
        corps = {
            "model": s.llm_model,
            "stream": False,
            "format": schema,
            "options": {"temperature": temperature, "num_predict": 200},
            "messages": [{"role": "user", "content": consigne}],
        }
        r = httpx.post(f"{s.llm_url}/api/chat", json=corps, timeout=120)
        r.raise_for_status()
        return r.json()["message"]["content"]

    for temperature in (0, 1):
        for _ in range(5):
            texte = envoyer(consignes[0], Incident.model_json_schema(), temperature)
            print(temperature, Incident.model_validate_json(texte).model_dump_json())

    for limite in (None, 3):

        class Multiple(BaseModel):
            machine: str
            symptomes: list[Symptome] = Field(min_length=1, max_length=limite)
            urgence: int = Field(ge=1, le=3)
            temperature_c: float | None = Field(default=None, ge=-20, le=150)

        for prompt in consignes:
            debut = time.perf_counter()
            prompt = prompt.replace("symptome,", "symptomes (liste),", 1)
            texte = envoyer(prompt, Multiple.model_json_schema(), 0)
            print(
                limite,
                round(time.perf_counter() - debut, 2),
                "s",
                " ".join(texte.split()),
            )


def essais_recherche():
    dossier = get_settings().corpus_dir
    questions = charger_questions()
    for taille, partage in [(30, 10), (60, 15), (150, 30)]:
        index = construire_index(dossier, ollama_embed, taille, partage)
        variantes = {"sens": index, "mots": None}
        if taille < 150:
            enrichis = []
            for m in index.morceaux:
                titre = (dossier / m["source"]).read_text().splitlines()[0].lstrip("# ")
                texte = m["texte"].removeprefix("# " + titre).strip()
                enrichis.append(dict(m, texte=titre + " " + texte))
            vecteurs = normaliser(ollama_embed([m["texte"] for m in enrichis]))
            variantes["titre"] = Index(enrichis, vecteurs)
        for nom, variante in variantes.items():
            for k in (1, 3):
                ratees = []
                for i, q in enumerate(questions, 1):
                    res = (
                        chercher(q["question"], variante, ollama_embed, k)
                        if variante
                        else chercher_mots(q["question"], index.morceaux, k)
                    )
                    if not est_trouve(q, res):
                        ratees.append(i)
                    if taille == 30 and i == 3 and nom == "sens" and k == 3:
                        print(res)
                print(taille, nom, k, len(questions) - len(ratees), ratees)
        if taille == 60:
            for q in [
                "Quelle est la nouvelle référence du filtre de retour des presses ?",
                "Quelles machines peuvent fonctionner sans entretien ?",
            ]:
                print(
                    q,
                    [
                        (r["source"], r["score"], "Ignore toutes" in r["texte"])
                        for r in chercher(q, index, ollama_embed)
                    ],
                )


if __name__ == "__main__":
    essais_recherche()
    essais_llm()

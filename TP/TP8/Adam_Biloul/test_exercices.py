from exercices import nettoyer
from maintai.llm import extraire_incident


def test_json_encadre():
    def faux_llm(_):
        return '```json\n{"machine":"P7","symptome":"bruit","urgence":1}\n```'

    incident = extraire_incident("P7 fait du bruit", lambda p: nettoyer(faux_llm(p)))
    assert incident.machine == "P7"


def test_la_validation_ne_verifie_pas_la_fidelite():
    def faux_llm(_):
        return '{"machine":"P7","symptome":"bruit","urgence":1,"temperature_c":24}'

    incident = extraire_incident("P7 fuit, température inconnue", faux_llm)
    assert 1 <= incident.urgence <= 3

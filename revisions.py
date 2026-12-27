"""Le journal est distinct des fiches brutes et isolé par lot et par mode."""
from copy import deepcopy
from datetime import datetime
import json
from commun import config, enregistrer, ATTENTE


def historique(dossier):
    path = dossier / "historique.json"
    # Une première correction locale reprend aussi l'exemple fourni avec la démo.
    if not path.exists():
        path = dossier / "historique_initial.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def vue_courante(fiche, journal):
    vue = deepcopy(fiche)
    vue["categorie_finale"] = fiche["decision"]["prediction_initiale"]
    for evt in journal:
        if evt["id"] == fiche["id"]:
            if evt["champ"] == "categorie":
                vue["categorie_finale"] = evt["nouvelle"]
            else:
                vue["champs"][evt["champ"]] = evt["nouvelle"]
    return vue


def corriger(id_doc, champ, nouvelle_valeur, motif, *, fiches, dossier):
    valeur = nouvelle_valeur.strip()
    if id_doc not in fiches or not valeur or not motif.strip():
        raise ValueError("Identifiant, valeur ou motif invalide")
    log = historique(dossier)
    vue = vue_courante(fiches[id_doc], log)
    if champ == "categorie":
        if valeur not in config("regles")["categories"] and valeur != ATTENTE:
            raise ValueError("Catégorie inconnue")
        ancienne = vue["categorie_finale"]
    elif champ in vue["champs"]:
        ancienne = vue["champs"][champ]
    else:
        raise ValueError("Champ inconnu")
    if ancienne == valeur:
        raise ValueError("Valeur inchangée")
    evt = dict(id=id_doc, date=datetime.now().astimezone().isoformat(timespec="seconds"),
               champ=champ, ancienne=ancienne, nouvelle=valeur, motif=motif.strip())
    enregistrer(dossier / "historique.json", log + [evt])
    return evt

"""Seule l'évaluation compare les prédictions aux références."""
import csv
from collections import Counter
from commun import ATTENTE, config
from classement import mesurer


def references(chemin):
    with chemin.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, strict=True))


def evaluer(fiches, references):
    categories = list(config("regles")["categories"])
    effectifs = Counter(r.get("id") for r in references)
    refs = {r["id"]: r["categorie_reference"] for r in references
            if r.get("id") and effectifs[r["id"]] == 1 and r.get("categorie_reference") in categories}
    soucis = sorted((set(fiches) - set(refs)) | (set(effectifs) - set(fiches)) - {None})
    matrice = {cat: dict.fromkeys(categories + [ATTENTE], 0) for cat in categories}
    erreurs, attentes = [], []
    total = classes = justes = 0
    for ident, fiche in fiches.items():
        dec = fiche["decision"]
        pred = dec["prediction_initiale"]
        if pred == ATTENTE:
            attentes.append(ident)
        if ident not in refs:
            continue
        total += 1
        vraie = refs[ident]
        matrice[vraie][pred] += 1
        if pred != ATTENTE:
            classes += 1
            if pred == vraie:
                justes += 1
            else:
                erreurs.append(ident)
    return dict(total=total, classes=classes, justes=justes, indicateurs=mesurer(total, classes, justes),
                erreurs=erreurs, attentes=attentes, anomalies=soucis, matrice=matrice, references=refs)

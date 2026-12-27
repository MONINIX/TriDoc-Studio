"""OUSSAMA • Bloc de travail. Lire docs/OUSSAMA.md puis lancer python verifier.py oussama."""
from commun import ATTENTE, normaliser


def classer(texte_brut, regles):
    """Renvoie scores, indices, prediction_initiale et motif. Voir docs/decision.json.
    Parcourir regles["categories"]. Chaque expression entière compte une seule fois.
    Normaliser chaque expression et le texte. Conserver le libellé d'origine dans indices.
    Décider dans l'ordre : texte vide, seuil insuffisant, égalité en tête, maximum unique.
    """
    scores = dict.fromkeys(regles["categories"], 0)
    indices = {nom: [] for nom in scores}

    # Les espaces délimitent les mots, y compris aux extrémités du texte.
    texte = f" {normaliser(texte_brut)} "
    for categorie, expressions in regles["categories"].items():
        for expression, poids in expressions.items():
            if f" {normaliser(expression)} " in texte:
                scores[categorie] += poids
                indices[categorie].append(expression)

    maximum = max(scores.values())
    gagnants = [nom for nom, score in scores.items() if score == maximum]

    prediction_initiale = ATTENTE
    if not texte_brut.strip():
        motif = "document vide"
    elif maximum < regles["seuil"]:
        motif = "score insuffisant"
    elif len(gagnants) > 1:
        motif = "égalité"
    else:
        prediction_initiale = gagnants[0]
        motif = "classé"

    return {
        "scores": scores,
        "indices": indices,
        "prediction_initiale": prediction_initiale,
        "motif": motif,
    }


def mesurer(total, classes, justes):
    """Renvoie un dictionnaire avec couverture, exactitude et part_correcte.
    Utiliser des pourcentages arrondis à 1 décimale. Retourner None pour tout
    indicateur dont le dénominateur est nul. Voir docs/OUSSAMA.md.
    """
    return {
        "couverture": round(100 * classes / total, 1) if total else None,
        "exactitude": round(100 * justes / classes, 1) if classes else None,
        "part_correcte": round(100 * justes / total, 1) if total else None,
    }

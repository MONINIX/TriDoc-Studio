"""Import local et lecture. Aucun import du module d'Oussama."""
import csv
from pathlib import Path
import subprocess

from commun import COLONNES
from extraction import valider_ligne, extraire_champs


def importer_lot(chemin):
    chemin = Path(chemin)
    entrees, rejets, ids = [], [], set()
    try:
        with chemin.open(encoding="utf-8-sig", newline="") as src:
            lecteur = csv.DictReader(src, strict=True)
            noms = lecteur.fieldnames or []
            if set(noms) != set(COLONNES) or len(noms) != len(COLONNES):
                return [], [dict(ligne=1, id="", motif="CSV vide ou en-tête invalide")]
            for brute in lecteur:
                ligne = {k: (brute.get(k) or "").strip() for k in COLONNES}
                probleme = valider_ligne(ligne, ids)
                if None in brute or None in brute.values():
                    probleme = "Nombre de colonnes incorrect"
                if probleme:
                    rejets.append(dict(ligne=lecteur.line_num, id=ligne["id"], motif=probleme))
                    continue
                ids.add(ligne["id"])
                ligne["_base"] = chemin.resolve().parent
                entrees.append(ligne)
            if not entrees and not rejets:
                rejets.append(dict(ligne=1, id="", motif="Lot sans document"))
    except (OSError, UnicodeError, csv.Error) as exc:
        rejets.append(dict(ligne=0, id="", motif="CSV non lisible : " + str(exc)))
    return entrees, rejets


def fichier(ligne, cle):
    base = ligne["_base"]
    chemin = (base / ligne[cle]).resolve()
    if ligne[cle] and base in chemin.parents and chemin.is_file():
        return chemin
    return None


def lire_document(ligne, mode_ocr=False):
    alertes = []
    texte, source = "", "aucune"
    image = fichier(ligne, "image")
    if mode_ocr:
        if image:
            try:
                resultat = subprocess.run(
                    ["tesseract", str(image), "stdout", "-l", "fra"],
                    capture_output=True, encoding="utf-8", timeout=25, check=True)
                if resultat.stdout.strip():
                    texte, source = resultat.stdout, "ocr"
                else:
                    alertes.append("OCR vide")
            except (OSError, UnicodeError, subprocess.SubprocessError):
                alertes.append("OCR indisponible ou lecture impossible")
        else:
            alertes.append("Image absente pour l’OCR")
    if source != "ocr":
        txt = fichier(ligne, "transcription")
        if txt:
            try:
                texte = txt.read_bytes().decode("utf-8-sig")
                source = "transcription"
                if mode_ocr:
                    alertes.append("Transcription de secours utilisée")
            except (OSError, UnicodeError):
                alertes.append("Transcription illisible")
        else:
            alertes.append("Transcription absente")
    if not texte.strip():
        alertes.append("document vide" if source != "aucune" else "source absente")
    champs, erreurs = extraire_champs(texte)
    return {**{k: ligne[k] for k in COLONNES[:3]}, "texte_brut": texte,
            "source": source, "champs": champs, "alertes": alertes + erreurs}

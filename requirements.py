"""Vérifie l'installation locale de TriDoc sans télécharger de paquets."""
import shutil
import sys


def main():
    if sys.version_info < (3, 10):
        sys.exit("TriDoc nécessite Python 3.10 ou plus récent.")

    print("Python", sys.version.split()[0], "- bibliothèque standard uniquement")
    try:
        from atelier import RACINE, langue_ocr
        from studio import FICHIERS, INTERFACE
        from verifier import base

        fichiers = [RACINE / "rapport.html", RACINE / "etat/demo/fiches.json",
                    RACINE / "etat/essai/fiches.json"]
        fichiers.extend(INTERFACE / nom for nom in FICHIERS.values())
        for chemin in fichiers:
            if not chemin.is_file():
                sys.exit(f"Fichier manquant : {chemin}")
        demo = RACINE / "etat/demo"
        if not any((demo / nom).is_file() for nom in ("historique_initial.json", "historique.json")):
            sys.exit("Historique de démonstration manquant dans etat/demo/.")
        base()
    except (ImportError, OSError, ValueError, AssertionError) as exc:
        sys.exit(f"Installation incomplète : {exc}")

    print("Fichiers du Studio présents. Outils facultatifs pour les images et PDF :")
    print("  Tesseract :", langue_ocr() or "aucun modèle fra ou eng détecté")
    for outil in ("pdftotext", "pdftoppm"):
        print(f"  {outil} :", shutil.which(outil) or "absent")


if __name__ == "__main__":
    main()

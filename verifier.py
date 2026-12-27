"""Vérifications indépendantes. Exemple : python verifier.py issam"""
import argparse
import csv
import json
from collections import Counter
from tempfile import TemporaryDirectory
from pathlib import Path
from commun import RACINE, ATTENTE, config, COLONNES

D = RACINE / "data"
E = D / "essai"
M = D / "demo"
R = config("regles")
V = RACINE / "docs"


def exiger(condition, message):
    if not condition:
        raise AssertionError(message)


def texte(ident):
    return (E / (ident + ".txt")).read_text(encoding="utf-8")


def csv_lire(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def base():
    exiger(len(config("champs")) == 4 and R["seuil"] == 3, "Revoir les configurations")
    for dossier, n in [(E, 5), (M, 30)]:
        lot = csv_lire(dossier / "lot.csv")
        ref = csv_lire(dossier / "reference.csv")
        ids = {r["id"] for r in lot}
        exiger(len(lot) == len(ids) == n, "Taille ou ID incorrect")
        exiger({r["id"] for r in ref} == ids - {"X001"} and len(ref) == len(ids-{"X001"}), "Références")
        for ligne in lot:
            t = (dossier / ligne["transcription"]).read_text(encoding="utf-8")
            exiger(bool(t.strip()) == (ligne["id"] != "X001"), "Texte vide inattendu")
            if dossier == M:
                exiger((M / ligne["image"]).read_bytes().startswith(b"\x89PNG"), "Image absente")
        if dossier == M:
            exiger(Counter(r["categorie_reference"] for r in ref) ==
                   {cat:10 for cat in R["categories"]}, "Répartition de la démo")
    print("BASE OK | 5 essais + 30 documents, 30 PNG, 3 catégories, 4 champs")
    print("Bloc issam : extraction.py   |   Bloc oussama : classement.py")


def lire(lieu=E):
    from lecture import importer_lot, lire_document
    lignes, rejets = importer_lot(lieu / "lot.csv")
    return {l["id"]: lire_document(l) for l in lignes}, rejets


def test_issam(n):
    from lecture import importer_lot, lire_document, extraire_champs
    if n == 1:
        docs, rejets = lire(M)
        exiger(len(docs)==30 and not rejets,"30 fiches valides attendues")
        exiger(docs["D014"]["champs"]["code_massar"] is None, "D014 sans code")
        exemple = json.loads((V / "fiche.json").read_text(encoding="utf-8"))
        exiger(lire()[0]["D017"] == exemple, "Comparer D017 à docs/fiche.json")
        return f"{len(docs)} fiches, {len(rejets)} rejets, fiche témoin D017 conforme"
    elif n == 5:
        fiche = lire()[0]["X001"]
        exiger(fiche["texte_brut"]=="" and "document vide" in fiche["alertes"] and
               all(v is None for v in fiche["champs"].values()), "Fiche vide à conserver")
        return f"X001 consultable, {len(fiche['champs'])} champs absents, statut document vide"
    elif n == 8:
        c, a = extraire_champs("Nom complet : Léo Test\nFormation : GLSID\nAnnée académique : 2026-2027")
        exiger(c == dict(nom="Léo Test",code_massar=None,filiere="GLSID",annee_universitaire="2026-2027")
               and len(a)==1,"Alias ou champ absent incorrect")
        return f"Nom {c['nom']}, code Massar {c['code_massar']}, {len(a)} alerte"
    elif n in (9,10):
        rows=csv_lire(E / "lot.csv")
        if n==9:
            rows.insert(1,rows[0].copy())
        else:
            rows[1]["date_reception"]="2026-02-31"
        with TemporaryDirectory() as d:
            path=Path(d)/"lot.csv"
            with path.open("w",newline="",encoding="utf-8") as f:
                w=csv.DictWriter(f,fieldnames=COLONNES)
                w.writeheader()
                w.writerows(rows)
            ok,ko=importer_lot(path)
            exiger(len(ok)==(5 if n==9 else 4) and len(ko)==1 and ko[0]["ligne"]==3 and
                   ko[0]["motif"], "Rejet motivé attendu à la ligne 3")
            return f"{len(ok)} lignes valides, ligne {ko[0]['ligne']} rejetée ({ko[0]['motif']})"
    elif n == 11:
        l=importer_lot(E/"lot.csv")[0][0]
        fiche=lire_document(l,mode_ocr=True)
        exiger(fiche["source"]=="transcription" and fiche["texte_brut"]==texte("D001")
               and any("secours" in a for a in fiche["alertes"]), "Vérifier le secours OCR")
        return f"Lecture par {fiche['source']}, secours signalé"


def test_oussama(n):
    from classement import classer, mesurer
    from revisions import historique, corriger, vue_courante
    def decision(t):
        return classer(t,R)
    if n in (2,3):
        cat="Attestation" if n==2 else "Relevé"
        d=decision(texte("D001" if n==2 else "D002"))
        exiger(d["prediction_initiale"]==cat and d["scores"][cat]==4 and d["motif"]=="classé",
               f"{cat} avec 4 points")
        return f"{d['prediction_initiale']} avec {d['scores'][cat]} points"
    elif n==4:
        f=json.loads((V/"fiche.json").read_text(encoding="utf-8"))
        f["decision"]=decision(f["texte_brut"])
        with TemporaryDirectory() as tmp:
            opts=dict(fiches={"D017":f},dossier=Path(tmp))
            corriger("D017","categorie","Convocation","Lecture du titre",**opts)
            corriger("D017","nom","Salma Test","Vérifié",**opts)
            v=vue_courante(f,historique(Path(tmp)))
            exiger(v["categorie_finale"]=="Convocation" and v["champs"]["nom"]=="Salma Test"
                   and f["champs"]["nom"]=="Salma Exemple" and f["texte_brut"]==texte("D017")
                   and f["decision"]["prediction_initiale"]==ATTENTE,"Préserver les originaux")
            return f"{len(historique(Path(tmp)))} révisions, catégorie finale {v['categorie_finale']}, texte initial intact"
    elif n==6:
        exiger(decision(texte("D017"))==json.loads((V/"decision.json").read_text(encoding="utf-8")),
               "Comparer D017 à docs/decision.json")
        return str(decision(texte("D017"))["scores"]) + " · à vérifier"
    elif n==7:
        for t,attendu,raison in [("   ",ATTENTE,"document vide"),("salle",ATTENTE,"score insuffisant"),
                ("CONVOCATION","Convocation","classé"),("RELEVE  DE NOTES","Relevé","classé"),
                ("centre d'examen, salle","Convocation","classé")]:
            d=decision(t)
            exiger(d["prediction_initiale"]==attendu and d["motif"]==raison, repr(t)+" : "+raison)
        exiger(decision("salles")["scores"]["Convocation"]==0,"Mots entiers uniquement")
        return ", ".join(t+" → "+decision(t)["prediction_initiale"] for t in ("salle","CONVOCATION","RELEVE DE NOTES"))
    elif n==12:
        exiger(mesurer(30,26,24)==dict(couverture=86.7,exactitude=92.3,part_correcte=80.0),
               "Mesures sur 30 documents")
        exiger(mesurer(4,0,0)==dict(couverture=0.0,exactitude=None,part_correcte=0.0)
               and mesurer(0,0,0)==dict(couverture=None,exactitude=None,part_correcte=None),
               "Un dénominateur nul donne None")
        return "Taux sur lot vide : " + str(mesurer(0,0,0))


def integration():
    from classement import classer
    from bilan import evaluer
    for dossier in (E,M):
        docs,rejets=lire(dossier)
        exiger(not rejets,"Rejet inattendu")
        for f in docs.values():
            f["decision"]=classer(f["texte_brut"],R)
        b=evaluer(docs,csv_lire(dossier/"reference.csv"))
        if dossier==E:
            exiger((b["total"],b["classes"],b["justes"])==(4,3,3) and b["anomalies"]==["X001"],
                   "Échec du bilan sur les essais")
            exiger(len(docs["D001"]["champs"])==4 and
                   docs["X001"]["decision"]["prediction_initiale"]==ATTENTE,"T02 ou T05")
        else:
            exiger(b["total"]==30 and "D017" in b["attentes"] and "D023" in b["erreurs"],
                   "D017 attend une vérification, D023 illustre une erreur")
        print(dossier.name, b["indicateurs"])


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("role",nargs="?",default="base",choices=["base","issam","oussama","tout"])
    role=ap.parse_args().role
    base()
    if role=="base":
        print("Contrôle des données uniquement. Utiliser tout pour tester les quatre fonctions.")
        return
    lignes=csv_lire(V/"tests.csv")
    erreurs=0
    for l in lignes:
        if role!="tout" and role!=l["responsable"].lower():
            continue
        n=int(l["id"][1:])
        try:
            detail=(test_issam if l["responsable"]=="Issam" else test_oussama)(n)
            etat="OK"

        except Exception as exc:
            erreurs+=1
            etat="À coder" if isinstance(exc,NotImplementedError) else "Échec"
            detail=type(exc).__name__+" - "+str(exc)
        l.update(statut=etat,obtenu=detail)
        print(l["id"],etat,detail if etat!="OK" else "")
    if role=="tout" and not erreurs:
        integration()
    dossier=RACINE/"exports"
    dossier.mkdir(exist_ok=True)
    with (dossier/("tests_"+role+".csv")).open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(lignes[0]))
        w.writerow({k: ("bloc" if k=="responsable" else k) for k in lignes[0]})
        w.writerows(l for l in lignes if role=="tout" or role==l["responsable"].lower())
    if erreurs:
        raise SystemExit("Compléter ou corriger les fonctions signalées puis relancer.")
    print("OK |",role)

if __name__=="__main__":
    main()

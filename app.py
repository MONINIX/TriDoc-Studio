"""Lancement après fusion. python app.py demo ou python app.py essai"""
import argparse
import csv
import json
from html import escape
from pathlib import Path

from commun import RACINE, ATTENTE, config, enregistrer, securiser_cellule
from lecture import importer_lot, lire_document
from classement import classer
from revisions import historique, vue_courante, corriger
from bilan import evaluer, references


def ecrire_csv(path, cles, lignes):
    with path.open("w", encoding="utf-8-sig", newline="") as fichier:
        writer = csv.DictWriter(fichier, fieldnames=cles)
        writer.writeheader()
        for ligne in lignes:
            writer.writerow({k: securiser_cellule(ligne.get(k)) for k in cles})


def afficher(b, fiches, journal, lieu, titre):
    """Rapport autonome. Les chaînes des documents sont échappées pour l'affichage."""
    h = lambda v: escape(str(v if v is not None else "introuvable"))
    categories = [*b["matrice"], ATTENTE]
    total = len(fiches)
    cartes, barres, table, liste = [], [], [], []
    for lib, cle in [("Couverture","couverture"),("Exactitude des classés","exactitude"),
                     ("Part correcte","part_correcte")]:
        val = b["indicateurs"][cle]
        txt = "Non calculable" if val is None else str(val).replace(".",",")+" %"
        cartes.append(f"<div>{lib}<strong>{txt}</strong></div>")
    for cat in categories:
        n = sum(f["decision"]["prediction_initiale"] == cat for f in fiches.values())
        barres.append(f'<div class="bar"><span>{h(cat)}</span><meter min="0" max="{total or 1}" value="{n}"></meter><b>{n}</b></div>')
    for ref, ligne in b["matrice"].items():
        cells = "".join(f'<td class="{"bon" if cat==ref else "autre" if ligne[cat] else ""}">{ligne[cat]}</td>' for cat in categories)
        table.append(f'<tr><th>{h(ref)}</th>{cells}</tr>')
    for ident, f in fiches.items():
        v = vue_courante(f, journal)
        dec = f["decision"]
        ini = dec["prediction_initiale"]
        badges = " · ".join(h(x) for x in f["alertes"])
        champs = "".join(f'<dt>{h(k)}</dt><dd>{h(val)}</dd>' for k,val in v["champs"].items())
        mots = "".join(f'<li>{h(cat)} <b>{n}</b> · {h(", ".join(dec["indices"][cat]) or "aucun indice")}</li>'
                       for cat,n in dec["scores"].items())
        hist = "".join(f'<li>{h(x["date"])} · {h(x["champ"])} · {h(x["ancienne"])} → {h(x["nouvelle"])} · {h(x["motif"])}</li>'
                       for x in journal if x["id"]==ident)
        scan = ""
        if titre.startswith("demo") and ident.isalnum() and (RACINE/"data"/"demo"/(ident+".png")).is_file():
            scan = f'<a href="../../data/demo/{ident}.png" target="_blank" rel="noopener">Ouvrir le scan de {ident}</a>'
        liste.append(f"""<details data-id="{h(ident).lower()}" data-cat="{h(ini)}">
<summary>{h(ident)}  ·  {h(v['champs'].get('nom'))} <b>{h(ini)} → {h(v['categorie_finale'])}</b></summary>
<p>{h(f['date_reception'])} · {h(f['provenance'])} · {h(f['source'])} · {h(dec['motif'])}</p>
<div class="grille"><div>{scan}<h3>Texte initial</h3><pre>{h(f['texte_brut']) or 'Document vide'}</pre>
<p class="alerte">{badges}</p></div><div><h3>Valeurs actuelles</h3><dl>{champs}</dl>
<h3>Points et indices</h3><ul>{mots}</ul></div></div>
<h3>Historique</h3><ul>{hist or '<li>Aucune correction</li>'}</ul></details>""")
    entetes = "".join("<th>"+h(c)+"</th>" for c in categories)
    options = "".join("<option>"+h(c)+"</option>" for c in categories)
    html = (RACINE/"rapport.html").read_text(encoding="utf-8")
    import string
    html = string.Template(html).substitute(titre=h(titre),nombre=total,evalues=b["total"],
        classes=b["classes"],justes=b["justes"],nb_erreurs=len(b["erreurs"]),
        anomalies=h(", ".join(b["anomalies"]) or "aucune"),cartes="".join(cartes),
        barres="".join(barres),entetes=entetes,table="".join(table),options=options,
        dossiers="".join(liste))
    (lieu/"rapport.html").write_text(html, encoding="utf-8")


def lancer(args):
    lot = RACINE/"data"/args.lot
    mode = args.lot + ("_ocr" if args.ocr else "")
    dossier = RACINE/"etat"/mode
    sortie = RACINE/"exports"/mode
    sortie.mkdir(parents=True, exist_ok=True)
    chemin = dossier/"fiches.json"
    if chemin.exists():
        fiches = json.loads(chemin.read_text(encoding="utf-8"))
        print("Relecture de la sauvegarde locale", chemin)
    else:
        lignes, rejets = importer_lot(lot/"lot.csv")
        ecrire_csv(sortie/"rejets.csv",["ligne","id","motif"],rejets)
        if not lignes:
            raise ValueError("Aucune ligne valide. Voir "+str(sortie/"rejets.csv"))
        fiches = {}
        regles = config("regles")
        for ligne in lignes:
            f = lire_document(ligne,args.ocr)
            f["decision"] = classer(f["texte_brut"],regles)
            fiches[f["id"]] = f
        enregistrer(chemin,fiches)
    if args.corriger:
        corriger(*args.corriger,fiches=fiches,dossier=dossier)
    journal = historique(dossier)
    b = evaluer(fiches,references(lot/"reference.csv"))
    enregistrer(sortie/"bilan.json",b)
    rows = {}
    for ident, f in fiches.items():
        v = vue_courante(f,journal)
        dec = f["decision"]
        rows[ident] = dict(id=ident,reference=b["references"].get(ident),
            prediction_initiale=dec["prediction_initiale"],motif=dec["motif"],
            scores=json.dumps(dec["scores"],ensure_ascii=False),categorie_finale=v["categorie_finale"],
            source=f["source"],**v["champs"])
    entetes = list(next(iter(rows.values())))
    for nom,ids in [("fiches",rows),("erreurs",b["erreurs"]),("a_verifier",b["attentes"])]:
        ecrire_csv(sortie/(nom+".csv"),entetes,[rows[i] for i in ids])
    ecrire_csv(sortie/"historique.csv",["id","date","champ","ancienne","nouvelle","motif"],journal)
    afficher(b,fiches,journal,sortie,mode)
    print("Rapport à ouvrir dans le navigateur :",sortie/"rapport.html")


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("lot",choices=["essai","demo"])
    ap.add_argument("--ocr",action="store_true")
    ap.add_argument("--corriger",nargs=4,metavar=("ID","CHAMP","VALEUR","MOTIF"))
    try:
        lancer(ap.parse_args())
    except NotImplementedError as exc:
        ap.exit(1, f"Fonction à programmer avant la fusion : {exc}\n")
    except (ValueError,OSError,csv.Error) as exc:
        ap.exit(1,str(exc)+"\n")

"""Crée l'archive de remise sans les imports personnels du Studio."""
import argparse
from datetime import datetime
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
FICHIERS = (
    "app.py","bilan.py","classement.py","commun.py","extraction.py","lecture.py",
    "revisions.py","verifier.py","regles.json","champs.json","rapport.html",
    "studio.py","atelier.py","tests_studio.py","README.md","GUIDE-CLI.md",
    "requirements.py","requirements.txt",
    "RESULTATS.md","docs/decision.json","docs/fiche.json","docs/tests.csv",
    "interface/index.html","interface/style.css","interface/bureau.js",
    "interface/DMSans_400Regular.ttf","interface/DMSans_700Bold.ttf","interface/OFL.txt"
)


def preparer(video):
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)/"TriDoc-Studio"
        def copier(nom):
            src=ROOT/nom
            dst=d/nom
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src,dst)
        for nom in FICHIERS:
            copier(nom)
        for lot in ("essai","demo"):
            for nom in ("lot.csv","reference.csv"):
                copier("data/"+lot+"/"+nom)
            ids=["D001","D002","D003","D017","X001"] if lot=="essai" else [f"D{i:03d}" for i in range(1,31)]
            for ident in ids:
                copier("data/"+lot+"/"+ident+".txt")
                if lot=="demo":
                    copier("data/demo/"+ident+".png")
        def run(*args):
            subprocess.run([sys.executable,"-B",*args],cwd=d,check=True)
        run("verifier.py","tout")
        run("app.py","essai")
        run("app.py","demo")
        run("app.py","demo","--corriger","D017","categorie","Convocation",
            "Démonstration : le titre fait foi, l’attestation est la pièce demandée.")
        run("tests_studio.py")
        shutil.copyfile(video,d/("Demonstration"+video.suffix.lower()))
        target=ROOT/"rendus"
        target.mkdir(exist_ok=True)
        dest=target/("TriDoc-Studio-avec-video-"+datetime.now().strftime("%Y%m%d-%H%M%S-%f")+".zip")
        tmpzip=Path(tmp)/"livraison.zip"
        with zipfile.ZipFile(tmpzip,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for f in sorted(d.rglob("*")):
                if f.is_file() and "__pycache__" not in f.parts:
                    z.write(f,f.relative_to(tmp))
        with zipfile.ZipFile(tmpzip) as z:
            if z.testzip() or any("espace_local/" in k for k in z.namelist()):
                raise ValueError("Contrôle de l’archive impossible")
        shutil.move(str(tmpzip),str(dest))
        print("Archive prête :",dest)
        print("Lire la vidéo et vérifier les données avant remise.")


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--video",type=Path,help="Fichier vidéo ou, par défaut, vidéo unique dans video/")
    v=ap.parse_args().video
    formats={".mp4",".mov",".mkv",".webm",".avi",".m4v"}
    if not v:
        videos=[p for p in (ROOT/"video").glob("*") if p.is_file() and p.suffix.lower() in formats]
        if len(videos)!=1:
            ap.error("Déposer un seul enregistrement dans video/ ou indiquer --video suivi du chemin.")
        v=videos[0]
    v=v.expanduser()
    if not v.is_file() or v.suffix.lower() not in formats or v.stat().st_size==0:
        ap.error("Vidéo introuvable, vide ou extension non prise en charge.")
    preparer(v)

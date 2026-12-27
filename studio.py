"""Lance TriDoc sur la machine locale. python3 studio.py"""
import argparse
import json
import threading
import webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlsplit
from atelier import Atelier, RACINE

INTERFACE=RACINE/"interface"
FICHIERS={"":"index.html","style.css":"style.css","bureau.js":"bureau.js",
          "regular.ttf":"DMSans_400Regular.ttf","bold.ttf":"DMSans_700Bold.ttf"}
TYPES={".html":"text/html; charset=utf-8",".css":"text/css",".js":"text/javascript",
       ".ttf":"font/ttf",".jpg":"image/jpeg",".jpeg":"image/jpeg",".png":"image/png",
       ".txt":"text/plain; charset=utf-8",".pdf":"application/pdf"}


class Requete(BaseHTTPRequestHandler):
    def envoyer(self,data,mime,statut=200,nom=None):
        self.send_response(statut)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(data)))
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("X-Frame-Options","SAMEORIGIN")
        self.send_header("Cache-Control","no-store")
        self.send_header("Referrer-Policy","no-referrer")
        if mime.startswith("text/html"):
            self.send_header("Content-Security-Policy","default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; frame-src 'self'; object-src 'none'; base-uri 'none'")
        if nom:
            self.send_header("Content-Disposition",'attachment; filename="'+nom+'"')
        self.end_headers()
        self.wfile.write(data)

    def json(self,data,statut=200):
        self.envoyer(json.dumps(data,ensure_ascii=False).encode(),"application/json; charset=utf-8",statut)

    def verifier(self):
        host=self.headers.get("Host","")
        port=self.server.server_port
        if host not in (f"127.0.0.1:{port}",f"localhost:{port}"):
            raise ValueError("Adresse locale requise")
        if self.headers.get("Origin") not in (None,"http://"+host):
            raise ValueError("Origine non autorisée")

    def do_GET(self):
        try:
            self.verifier()
            req=urlsplit(self.path)
            path=req.path[1:]
            q=parse_qs(req.query)
            lot=q.get("lot",["demo"])[0]
            if path in FICHIERS:
                f=INTERFACE/FICHIERS[path]
                return self.envoyer(f.read_bytes(),TYPES[f.suffix])
            with self.server.verrou:
                a=self.server.atelier
                if path=="api/lot":
                    return self.json(a.charger(lot))
                if path=="api/original":
                    f=a.source(lot,q["id"][0])
                    return self.envoyer(f.read_bytes(),TYPES[f.suffix])
                if path=="api/export":
                    cle=q["choix"][0]
                    return self.envoyer(a.exporter(lot,cle),"text/csv; charset=utf-8",nom=f"{lot}-{cle}.csv")
            self.json({"erreur":"Introuvable"},404)
        except (ValueError,KeyError,OSError) as ex:
            self.json({"erreur":str(ex)},400)

    def do_POST(self):
        try:
            self.verifier()
            n=int(self.headers.get("Content-Length","0"))
            if self.headers.get("X-TriDoc")!="1" or self.headers.get_content_type()!="application/json":
                raise ValueError("Requête attendue depuis TriDoc")
            if n<=0 or n>12582912:
                raise ValueError("Taille de requête invalide")
            p=json.loads(self.rfile.read(n))
            if not isinstance(p,dict):
                raise ValueError("Données invalides")
            with self.server.verrou:
                a=self.server.atelier
                if self.path=="/api/import":
                    try:
                        ident=a.importer(p)
                    except (ValueError,TypeError) as ex:
                        a.rejet(p.get("nom","Document"),str(ex))
                        raise
                    return self.json({"id":ident})
                if self.path=="/api/action":
                    a.agir(p)
                    return self.json({"ok":True})
                self.json({"erreur":"Action inconnue"},404)
        except (KeyError,TypeError,AttributeError,ValueError,OSError) as ex:
            self.json({"erreur":str(ex)},400)

    def log_message(self,*args):
        pass


def serveur(port=8765,atelier=None):
    s=ThreadingHTTPServer(("127.0.0.1",port),Requete)
    s.verrou=threading.RLock()
    s.atelier=atelier or Atelier()
    return s


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--port",type=int,default=8765)
    ap.add_argument("--sans-navigateur",action="store_true")
    args=ap.parse_args()
    try:
        srv=serveur(args.port)
    except OSError:
        srv=serveur(0)
    url=f"http://127.0.0.1:{srv.server_port}/"
    print("TriDoc •",url,"• Ctrl+C pour arrêter",flush=True)
    if not args.sans_navigateur:
        threading.Timer(0.6,webbrowser.open,args=(url,)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()

# TriDoc • Sujet 2 • Issam et Oussama

Le programme lit des fichiers locaux, extrait quatre champs et trie les documents selon un dictionnaire de mots-clés. Il conserve l’original, les corrections et un bilan avant correction. Les 30 documents et leurs images sont fictifs.

## Lancement local

Utiliser Python 3.10 ou plus récent. Ouvrir un terminal dans le dossier contenant app.py. Le mode texte n'exige aucune bibliothèque externe. Sous Windows, remplacer python3 par py si nécessaire.

```sh
python3 verifier.py
python3 verifier.py tout
python3 app.py essai
python3 app.py demo
```

Le premier contrôle examine les données. Le deuxième exécute les douze tests et les contrôles d’intégration. Les commandes suivantes traitent les lots essai et demo. Le rapport se trouve dans exports/demo/rapport.html. Ouvrir ce fichier dans le navigateur après décompression du dossier complet. Le rapport est interactif. Cliquer sur une fiche pour lire le texte et consulter l'historique. Les images sont dans data/demo.

## Correction manuelle

La démonstration inclut déjà la correction de D017. Depuis le terminal, exécuter une seule fois cette commande pour corriger D021 puis actualiser le rapport.

```sh
python3 app.py demo --corriger D021 categorie "Convocation" "Invitation à une épreuve en salle B12"
```

Les champs modifiables sont categorie, nom, code_massar, filiere et annee_universitaire. Les indicateurs, les erreurs et a_verifier.csv s’appuient sur la prédiction initiale. Le journal local `etat/demo/historique.json` reprend la correction initiale et conserve les suivantes.

Pour recalculer les fiches après une modification des règles, travailler dans une copie du projet. Déplacer `etat/demo/fiches.json` hors de cette copie, puis relancer `python3 app.py demo`. Garder `historique_initial.json` pour conserver l’exemple D017. Le lot essai est indépendant.

## Fichiers et limites

- Les métadonnées de lot.csv sont id, date_reception, provenance, image et transcription. Les chemins sont relatifs au dossier du lot. Un dossier vide reste consultable. Un ID répété ou une date invalide sont signalés dans rejets.csv.
- Les références de reference.csv servent uniquement à mesurer les résultats. Les champs sont décrits dans champs.json et les poids dans regles.json.
- Le calcul retient chaque expression reconnue une seule fois. Les variantes non prévues ou les mots décrivant une pièce jointe peuvent induire une erreur. Les données de démonstration ne mesurent pas la performance sur tous les documents réels.
- En option, python3 app.py demo --ocr tente une lecture avec Tesseract installé localement et le modèle français fra. Les sorties sont dans exports/demo_ocr. Une lecture de secours est signalée comme transcription. Le résultat TXT ne démontre pas la qualité de l'OCR.

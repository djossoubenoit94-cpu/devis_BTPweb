# Devis BTP — Application web réelle

**Frontend + Backend** pour créer des devis de construction professionnels au Bénin.

- **Backend** : Flask (Python) + SQLite
- **Frontend** : HTML / CSS (templates Jinja2)
- **PDF** : ReportLab (logo + nom entreprise obligatoires)
- **100 % local** — pas de cloud

## Architecture

```
devis_btp_app/
├── app.py                 # Backend Flask (routes API + pages)
├── db.py                  # Couche données SQLite
├── config.py
├── services/
│   └── pdf_generator.py   # Génération PDF
├── templates/             # Frontend HTML
├── static/
│   ├── css/style.css
│   └── uploads/           # Logos
└── data/                  # Base SQLite
```

## Installation

```bash
cd devis_btp_app
python3 -m venv venv
source venv/bin/activate      # Windows : venv\Scripts\activate
pip install -r requirements.txt
```

## Lancement

```bash
source venv/bin/activate
python app.py
```

Ouvrir dans le navigateur : **http://127.0.0.1:5000**

## Premiers pas

1. **Mon entreprise** → nom + **logo** (obligatoires)
2. Matériaux / Main-d'œuvre → prix locaux
3. **Nouveau devis** → client, objet, lots
4. Ajouter les lignes → enregistrer totaux
5. **Télécharger le PDF** (avec votre logo)

## Fonctionnalités

- Devis projet complet (lots) ou travaux spécifiques
- Avenant (sans écraser l'original)
- Duplication de devis
- Catalogue matériaux + briques/parpaings
- Main-d'œuvre
- Calculs automatiques + TVA optionnelle
- Montant en lettres (français)
- PDF pro sans marque logicielle
- Historique, statuts, recherche

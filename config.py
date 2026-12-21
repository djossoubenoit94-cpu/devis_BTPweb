"""Configuration Devis BTP"""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
DB_PATH = DATA_DIR / "devis.db"
SECRET_KEY = "devis-btp-benin-local-2026"

DATA_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

COLORS = {
    "primary": "#17324D",
    "secondary": "#F28C28",
    "bg": "#F4F6F8",
    "success": "#27864B",
}

UNITS = [
    "unité", "pièce", "sac", "kg", "tonne",
    "m", "m²", "m³", "voyage", "forfait", "journée", "heure",
]

QUOTE_STATUSES = ["Brouillon", "Envoyé", "En attente", "Accepté", "Refusé", "Terminé"]

QUOTE_TYPES = {
    "complet": "Projet complet (A à Z)",
    "specifique": "Travaux spécifiques",
    "avenant": "Avenant",
}

DEFAULT_LOTS = [
    {"code": "LOT 01", "title": "Travaux préparatoires"},
    {"code": "LOT 02", "title": "Infrastructure et fondations"},
    {"code": "LOT 03", "title": "Gros œuvre et élévation"},
    {"code": "LOT 04", "title": "Charpente et couverture"},
    {"code": "LOT 05", "title": "Menuiserie"},
    {"code": "LOT 06", "title": "Plomberie et assainissement"},
    {"code": "LOT 07", "title": "Électricité"},
    {"code": "LOT 08", "title": "Enduits et finitions"},
    {"code": "LOT 09", "title": "Aménagements extérieurs"},
]

SPECIFIC_CATEGORIES = [
    "Fondations", "Soubassement", "Élévation des murs", "Dallage",
    "Toiture", "Menuiserie", "Plomberie", "Électricité",
    "Crépissage", "Carrelage", "Peinture", "Clôture", "Rénovation", "Autres travaux",
]

DEFAULT_MATERIALS = [
    ("Ciment et liants", "Ciment (sac 50 kg)", "sac", 0),
    ("Ciment et liants", "Chaux", "sac", 0),
    ("Sable", "Sable fin", "m³", 0),
    ("Sable", "Sable grossier", "m³", 0),
    ("Sable", "Sable lavé", "m³", 0),
    ("Gravier", "Gravier fin", "m³", 0),
    ("Gravier", "Gravier moyen", "m³", 0),
    ("Gravier", "Gravier grossier", "m³", 0),
    ("Ferraillage", "Fer à béton Ø8", "kg", 0),
    ("Ferraillage", "Fer à béton Ø10", "kg", 0),
    ("Ferraillage", "Fer à béton Ø12", "kg", 0),
    ("Ferraillage", "Fil d'attache", "kg", 0),
    ("Ferraillage", "Treillis soudé", "m²", 0),
    ("Coffrage", "Bois de coffrage", "m³", 0),
    ("Coffrage", "Pointes", "kg", 0),
    ("Autres", "Eau", "m³", 0),
    ("Autres", "Carreaux", "m²", 0),
    ("Autres", "Peinture", "litre", 0),
    ("Autres", "Tôles", "pièce", 0),
    ("Autres", "Portes", "pièce", 0),
    ("Autres", "Fenêtres", "pièce", 0),
]

DEFAULT_BRICKS = [
    ("Parpaing creux 10 cm", 40, 20, 10),
    ("Parpaing creux 15 cm", 40, 20, 15),
    ("Parpaing creux 20 cm", 40, 20, 20),
    ("Parpaing plein", 40, 20, 20),
    ("Parpaing d'angle", 40, 20, 20),
    ("Hourdis", 50, 20, 16),
    ("Brique pleine", 22, 10.5, 10.5),
    ("Brique creuse", 22, 10.5, 10.5),
    ("Brique de terre comprimée (BTC)", 29.5, 14, 9),
]

DEFAULT_LABOR = [
    ("Fouilles", "m³"),
    ("Maçonnerie", "m²"),
    ("Pose de briques / parpaings", "m²"),
    ("Élévation des murs", "m²"),
    ("Ferraillage", "kg"),
    ("Coffrage", "m²"),
    ("Coulage du béton", "m³"),
    ("Crépissage", "m²"),
    ("Dallage", "m²"),
    ("Carrelage", "m²"),
    ("Peinture", "m²"),
    ("Charpente", "m²"),
    ("Couverture", "m²"),
    ("Plomberie", "forfait"),
    ("Électricité", "forfait"),
    ("Menuiserie", "forfait"),
]

"""Backend — couche base de données SQLite"""
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
from config import DB_PATH, DEFAULT_MATERIALS, DEFAULT_BRICKS, DEFAULT_LABOR


def get_conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False, timeout=60)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA journal_mode=DELETE")
        conn.execute("PRAGMA foreign_keys=ON")
    except Exception:
        pass
    return conn


def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS company (
        id INTEGER PRIMARY KEY CHECK (id=1),
        name TEXT DEFAULT '', manager TEXT DEFAULT '', activity TEXT DEFAULT '',
        description TEXT DEFAULT '', phone TEXT DEFAULT '', whatsapp TEXT DEFAULT '',
        email TEXT DEFAULT '', address TEXT DEFAULT '', country TEXT DEFAULT 'Bénin',
        department TEXT DEFAULT '', commune TEXT DEFAULT '', arrondissement TEXT DEFAULT '',
        quartier TEXT DEFAULT '', ifu TEXT DEFAULT '', rccm TEXT DEFAULT '',
        logo_path TEXT DEFAULT '', primary_color TEXT DEFAULT '#17324D',
        secondary_color TEXT DEFAULT '#F28C28', logo_position TEXT DEFAULT 'left',
        updated_at TEXT
    );
    CREATE TABLE IF NOT EXISTS materials (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT NOT NULL, name TEXT NOT NULL, unit TEXT DEFAULT 'pièce',
        price REAL DEFAULT 0, length_cm REAL, width_cm REAL, height_cm REAL,
        is_brick INTEGER DEFAULT 0, created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS labor (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, description TEXT DEFAULT '',
        unit TEXT DEFAULT 'forfait', price REAL DEFAULT 0, created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS quotes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        number TEXT UNIQUE NOT NULL, quote_type TEXT NOT NULL,
        status TEXT DEFAULT 'Brouillon', title TEXT DEFAULT '', object TEXT DEFAULT '',
        description TEXT DEFAULT '', validity_days INTEGER DEFAULT 30,
        execution_delay TEXT DEFAULT '', observations TEXT DEFAULT '',
        client_name TEXT DEFAULT '', client_phone TEXT DEFAULT '',
        client_whatsapp TEXT DEFAULT '', client_address TEXT DEFAULT '',
        client_email TEXT DEFAULT '',
        owner_same_as_client INTEGER DEFAULT 1,
        owner_name TEXT DEFAULT '', owner_phone TEXT DEFAULT '', owner_address TEXT DEFAULT '',
        site_country TEXT DEFAULT 'Bénin', site_department TEXT DEFAULT '',
        site_commune TEXT DEFAULT '', site_arrondissement TEXT DEFAULT '',
        site_quartier TEXT DEFAULT '', site_address TEXT DEFAULT '',
        transport REAL DEFAULT 0, divers REAL DEFAULT 0, discount REAL DEFAULT 0,
        tva_enabled INTEGER DEFAULT 0, tva_rate REAL DEFAULT 18,
        total_materials REAL DEFAULT 0, total_labor REAL DEFAULT 0,
        subtotal REAL DEFAULT 0, total_general REAL DEFAULT 0,
        parent_quote_id INTEGER, avenant_ref TEXT DEFAULT '',
        created_at TEXT, updated_at TEXT
    );
    CREATE TABLE IF NOT EXISTS quote_lots (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        quote_id INTEGER NOT NULL, code TEXT DEFAULT '', title TEXT NOT NULL,
        sort_order INTEGER DEFAULT 0,
        FOREIGN KEY (quote_id) REFERENCES quotes(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS quote_lines (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        quote_id INTEGER NOT NULL, lot_id INTEGER,
        line_type TEXT DEFAULT 'material', designation TEXT NOT NULL,
        description TEXT DEFAULT '', unit TEXT DEFAULT 'unité',
        quantity REAL DEFAULT 1, unit_price REAL DEFAULT 0, amount REAL DEFAULT 0,
        sort_order INTEGER DEFAULT 0,
        FOREIGN KEY (quote_id) REFERENCES quotes(id) ON DELETE CASCADE
    );
    """)
    conn.commit()

    if c.execute("SELECT COUNT(*) FROM company").fetchone()[0] == 0:
        c.execute(
            "INSERT INTO company (id, name, country, updated_at) VALUES (1, '', 'Bénin', ?)",
            (datetime.now().isoformat(),),
        )
        conn.commit()

    if c.execute("SELECT COUNT(*) FROM materials").fetchone()[0] == 0:
        now = datetime.now().isoformat()
        for cat, name, unit, price in DEFAULT_MATERIALS:
            c.execute(
                "INSERT INTO materials (category,name,unit,price,is_brick,created_at) VALUES (?,?,?,?,0,?)",
                (cat, name, unit, price, now),
            )
        for name, L, W, H in DEFAULT_BRICKS:
            c.execute(
                "INSERT INTO materials (category,name,unit,price,length_cm,width_cm,height_cm,is_brick,created_at) VALUES (?,?,?,?,?,?,?,1,?)",
                ("Briques et parpaings", name, "pièce", 0, L, W, H, now),
            )
        conn.commit()

    if c.execute("SELECT COUNT(*) FROM labor").fetchone()[0] == 0:
        now = datetime.now().isoformat()
        for name, unit in DEFAULT_LABOR:
            c.execute(
                "INSERT INTO labor (name,unit,price,created_at) VALUES (?,?,0,?)",
                (name, unit, now),
            )
        conn.commit()
    conn.close()


def row_to_dict(row) -> Optional[Dict]:
    return dict(row) if row else None


def get_company() -> Dict:
    conn = get_conn()
    row = conn.execute("SELECT * FROM company WHERE id=1").fetchone()
    conn.close()
    return row_to_dict(row) or {}


def save_company(data: Dict):
    conn = get_conn()
    fields = [
        "name", "manager", "activity", "description", "phone", "whatsapp",
        "email", "address", "country", "department", "commune", "arrondissement",
        "quartier", "ifu", "rccm", "logo_path", "primary_color", "secondary_color",
        "logo_position", "updated_at",
    ]
    data = dict(data)
    data["updated_at"] = datetime.now().isoformat()
    sets = ", ".join(f"{f}=?" for f in fields)
    vals = [data.get(f, "") for f in fields]
    conn.execute(f"UPDATE company SET {sets} WHERE id=1", vals)
    conn.commit()
    conn.close()


def list_materials(bricks_only=False, category=None) -> List[Dict]:
    conn = get_conn()
    q, p = "SELECT * FROM materials WHERE 1=1", []
    if bricks_only:
        q += " AND is_brick=1"
    if category:
        q += " AND category=?"; p.append(category)
    q += " ORDER BY category, name"
    rows = conn.execute(q, p).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_material(data: Dict) -> int:
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        "INSERT INTO materials (category,name,unit,price,length_cm,width_cm,height_cm,is_brick,created_at) VALUES (?,?,?,?,?,?,?,?,?)",
        (
            data.get("category", "Autres"), data["name"], data.get("unit", "pièce"),
            float(data.get("price") or 0), data.get("length_cm"), data.get("width_cm"),
            data.get("height_cm"), 1 if data.get("is_brick") else 0,
            datetime.now().isoformat(),
        ),
    )
    conn.commit()
    mid = c.lastrowid
    conn.close()
    return mid


def update_material(mid: int, data: Dict):
    conn = get_conn()
    conn.execute(
        "UPDATE materials SET category=?, name=?, unit=?, price=?, length_cm=?, width_cm=?, height_cm=? WHERE id=?",
        (
            data.get("category"), data["name"], data.get("unit"), float(data.get("price") or 0),
            data.get("length_cm"), data.get("width_cm"), data.get("height_cm"), mid,
        ),
    )
    conn.commit()
    conn.close()


def delete_material(mid: int):
    conn = get_conn()
    conn.execute("DELETE FROM materials WHERE id=?", (mid,))
    conn.commit()
    conn.close()


def list_labor() -> List[Dict]:
    conn = get_conn()
    rows = conn.execute("SELECT * FROM labor ORDER BY name").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_labor(data: Dict) -> int:
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        "INSERT INTO labor (name,description,unit,price,created_at) VALUES (?,?,?,?,?)",
        (data["name"], data.get("description", ""), data.get("unit", "forfait"),
         float(data.get("price") or 0), datetime.now().isoformat()),
    )
    conn.commit()
    lid = c.lastrowid
    conn.close()
    return lid


def update_labor(lid: int, data: Dict):
    conn = get_conn()
    conn.execute(
        "UPDATE labor SET name=?, description=?, unit=?, price=? WHERE id=?",
        (data["name"], data.get("description", ""), data.get("unit"), float(data.get("price") or 0), lid),
    )
    conn.commit()
    conn.close()


def delete_labor(lid: int):
    conn = get_conn()
    conn.execute("DELETE FROM labor WHERE id=?", (lid,))
    conn.commit()
    conn.close()


def next_quote_number() -> str:
    conn = get_conn()
    year = datetime.now().year
    n = conn.execute("SELECT COUNT(*) FROM quotes WHERE number LIKE ?", (f"%{year}%",)).fetchone()[0] + 1
    conn.close()
    return f"DEV-{year}-{n:04d}"


def create_quote(data: Dict) -> int:
    conn = get_conn()
    c = conn.cursor()
    now = datetime.now().isoformat()
    number = data.get("number") or next_quote_number()
    c.execute(
        """INSERT INTO quotes (
            number, quote_type, status, title, object, description, validity_days,
            execution_delay, observations, client_name, client_phone, client_whatsapp,
            client_address, client_email, owner_same_as_client, owner_name, owner_phone,
            owner_address, site_country, site_department, site_commune, site_arrondissement,
            site_quartier, site_address, transport, divers, discount, tva_enabled, tva_rate,
            total_materials, total_labor, subtotal, total_general, parent_quote_id,
            avenant_ref, created_at, updated_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            number, data.get("quote_type", "specifique"), data.get("status", "Brouillon"),
            data.get("title", ""), data.get("object", ""), data.get("description", ""),
            int(data.get("validity_days") or 30), data.get("execution_delay", ""),
            data.get("observations", ""), data.get("client_name", ""),
            data.get("client_phone", ""), data.get("client_whatsapp", ""),
            data.get("client_address", ""), data.get("client_email", ""),
            1 if data.get("owner_same_as_client", True) else 0,
            data.get("owner_name", ""), data.get("owner_phone", ""), data.get("owner_address", ""),
            data.get("site_country", "Bénin"), data.get("site_department", ""),
            data.get("site_commune", ""), data.get("site_arrondissement", ""),
            data.get("site_quartier", ""), data.get("site_address", ""),
            float(data.get("transport") or 0), float(data.get("divers") or 0),
            float(data.get("discount") or 0), 1 if data.get("tva_enabled") else 0,
            float(data.get("tva_rate") or 18), float(data.get("total_materials") or 0),
            float(data.get("total_labor") or 0), float(data.get("subtotal") or 0),
            float(data.get("total_general") or 0), data.get("parent_quote_id"),
            data.get("avenant_ref", ""), now, now,
        ),
    )
    qid = c.lastrowid
    conn.commit()
    conn.close()
    return qid


def update_quote(qid: int, data: Dict):
    conn = get_conn()
    data = dict(data)
    data["updated_at"] = datetime.now().isoformat()
    fields = [
        "status", "title", "object", "description", "validity_days", "execution_delay",
        "observations", "client_name", "client_phone", "client_whatsapp", "client_address",
        "client_email", "owner_same_as_client", "owner_name", "owner_phone", "owner_address",
        "site_country", "site_department", "site_commune", "site_arrondissement",
        "site_quartier", "site_address", "transport", "divers", "discount", "tva_enabled",
        "tva_rate", "total_materials", "total_labor", "subtotal", "total_general", "updated_at",
    ]
    sets = ", ".join(f"{f}=?" for f in fields)
    vals = []
    for f in fields:
        v = data.get(f)
        if f in ("owner_same_as_client", "tva_enabled"):
            v = 1 if v else 0
        vals.append(v)
    vals.append(qid)
    conn.execute(f"UPDATE quotes SET {sets} WHERE id=?", vals)
    conn.commit()
    conn.close()


def get_quote(qid: int) -> Optional[Dict]:
    conn = get_conn()
    row = conn.execute("SELECT * FROM quotes WHERE id=?", (qid,)).fetchone()
    conn.close()
    return row_to_dict(row)


def list_quotes(search="", status="", qtype="") -> List[Dict]:
    conn = get_conn()
    q, p = "SELECT * FROM quotes WHERE 1=1", []
    if search:
        q += " AND (number LIKE ? OR client_name LIKE ? OR title LIKE ?)"
        s = f"%{search}%"; p.extend([s, s, s])
    if status:
        q += " AND status=?"; p.append(status)
    if qtype:
        q += " AND quote_type=?"; p.append(qtype)
    q += " ORDER BY created_at DESC"
    rows = conn.execute(q, p).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_quote(qid: int):
    conn = get_conn()
    conn.execute("DELETE FROM quote_lines WHERE quote_id=?", (qid,))
    conn.execute("DELETE FROM quote_lots WHERE quote_id=?", (qid,))
    conn.execute("DELETE FROM quotes WHERE id=?", (qid,))
    conn.commit()
    conn.close()


def count_stats() -> Dict:
    conn = get_conn()
    total = conn.execute("SELECT COUNT(*) FROM quotes").fetchone()[0]
    rows = conn.execute("SELECT status, COUNT(*) c FROM quotes GROUP BY status").fetchall()
    conn.close()
    d = {"total": total}
    for r in rows:
        d[r["status"]] = r["c"]
    return d


def add_lot(quote_id: int, code: str, title: str, sort_order: int = 0) -> int:
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        "INSERT INTO quote_lots (quote_id, code, title, sort_order) VALUES (?,?,?,?)",
        (quote_id, code, title, sort_order),
    )
    conn.commit()
    lid = c.lastrowid
    conn.close()
    return lid


def list_lots(quote_id: int) -> List[Dict]:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM quote_lots WHERE quote_id=? ORDER BY sort_order, id", (quote_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_line(quote_id: int, data: Dict) -> int:
    qty = float(data.get("quantity") or 1)
    price = float(data.get("unit_price") or 0)
    amount = qty * price
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        """INSERT INTO quote_lines
           (quote_id, lot_id, line_type, designation, description, unit, quantity, unit_price, amount, sort_order)
           VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (
            quote_id, data.get("lot_id"), data.get("line_type", "material"),
            data["designation"], data.get("description", ""), data.get("unit", "unité"),
            qty, price, amount, data.get("sort_order", 0),
        ),
    )
    conn.commit()
    lid = c.lastrowid
    conn.close()
    return lid


def list_lines(quote_id: int) -> List[Dict]:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM quote_lines WHERE quote_id=? ORDER BY sort_order, id", (quote_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_line(line_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM quote_lines WHERE id=?", (line_id,))
    conn.commit()
    conn.close()


def recalculate(quote_id: int):
    lines = list_lines(quote_id)
    total_mat = sum(float(l.get("amount") or 0) for l in lines if l.get("line_type") == "material")
    total_lab = sum(float(l.get("amount") or 0) for l in lines if l.get("line_type") == "labor")
    q = get_quote(quote_id)
    if not q:
        return
    transport = float(q.get("transport") or 0)
    divers = float(q.get("divers") or 0)
    discount = float(q.get("discount") or 0)
    sub = total_mat + total_lab + transport + divers - discount
    tva = sub * float(q.get("tva_rate") or 18) / 100 if q.get("tva_enabled") else 0
    update_quote(quote_id, {
        **q,
        "total_materials": round(total_mat),
        "total_labor": round(total_lab),
        "subtotal": round(sub),
        "total_general": round(sub + tva),
    })


def duplicate_quote(qid: int) -> int:
    src = get_quote(qid)
    if not src:
        raise ValueError("Devis introuvable")
    data = dict(src)
    data.pop("id", None)
    data["number"] = next_quote_number()
    data["status"] = "Brouillon"
    data["parent_quote_id"] = None
    data["avenant_ref"] = ""
    new_id = create_quote(data)
    lot_map = {}
    for lot in list_lots(qid):
        nid = add_lot(new_id, lot.get("code", ""), lot["title"], lot.get("sort_order", 0))
        lot_map[lot["id"]] = nid
    for ln in list_lines(qid):
        add_line(new_id, {
            "lot_id": lot_map.get(ln.get("lot_id")),
            "line_type": ln.get("line_type", "material"),
            "designation": ln["designation"],
            "description": ln.get("description", ""),
            "unit": ln.get("unit", "unité"),
            "quantity": ln.get("quantity", 1),
            "unit_price": ln.get("unit_price", 0),
        })
    recalculate(new_id)
    return new_id


def create_avenant(parent_id: int) -> int:
    parent = get_quote(parent_id)
    if not parent:
        raise ValueError("Devis parent introuvable")
    data = dict(parent)
    data.pop("id", None)
    data["number"] = next_quote_number()
    data["quote_type"] = "avenant"
    data["status"] = "Brouillon"
    data["parent_quote_id"] = parent_id
    data["avenant_ref"] = f"Avenant de {parent['number']}"
    data["title"] = f"Avenant — {parent.get('title') or parent['number']}"
    data["object"] = data["title"]
    new_id = create_quote(data)
    lot_map = {}
    for lot in list_lots(parent_id):
        nid = add_lot(new_id, lot.get("code", ""), lot["title"], lot.get("sort_order", 0))
        lot_map[lot["id"]] = nid
    for ln in list_lines(parent_id):
        add_line(new_id, {
            "lot_id": lot_map.get(ln.get("lot_id")),
            "line_type": ln.get("line_type", "material"),
            "designation": ln["designation"],
            "unit": ln.get("unit", "unité"),
            "quantity": ln.get("quantity", 1),
            "unit_price": ln.get("unit_price", 0),
        })
    recalculate(new_id)
    return new_id

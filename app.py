"""
Devis BTP — Application web réelle
Backend Flask + Frontend HTML/CSS/JS
"""
import os
from pathlib import Path
from flask import (
    Flask, render_template, request, redirect, url_for, flash,
    send_file, jsonify, session,
)
from werkzeug.utils import secure_filename
from io import BytesIO

import db
from config import (
    SECRET_KEY, UPLOAD_DIR, UNITS, QUOTE_STATUSES, QUOTE_TYPES,
    DEFAULT_LOTS, SPECIFIC_CATEGORIES, COLORS,
)
from services.pdf_generator import generate_quote_pdf, format_fcfa

app = Flask(__name__)
app.secret_key = SECRET_KEY
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 Mo

ALLOWED_LOGO = {"png", "jpg", "jpeg", "webp"}


def company_ready():
    c = db.get_company()
    name_ok = bool((c.get("name") or "").strip())
    logo = c.get("logo_path") or ""
    logo_ok = bool(logo and Path(logo).exists())
    return name_ok and logo_ok, c


@app.context_processor
def inject_globals():
    ready, company = company_ready()
    return {
        "company": company,
        "company_ready": ready,
        "COLORS": COLORS,
        "format_fcfa": format_fcfa,
        "QUOTE_TYPES": QUOTE_TYPES,
        "QUOTE_STATUSES": QUOTE_STATUSES,
    }


# ---------- Accueil ----------
@app.route("/")
def index():
    stats = db.count_stats()
    recent = db.list_quotes()[:8]
    return render_template("index.html", stats=stats, recent=recent)


# ---------- Entreprise ----------
@app.route("/entreprise", methods=["GET", "POST"])
def entreprise():
    company = db.get_company()
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        logo_path = company.get("logo_path") or ""
        file = request.files.get("logo")
        if file and file.filename:
            ext = file.filename.rsplit(".", 1)[-1].lower()
            if ext in ALLOWED_LOGO:
                UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
                fname = f"logo.{ext}"
                dest = UPLOAD_DIR / fname
                file.save(dest)
                logo_path = str(dest)
        errors = []
        if not name:
            errors.append("Le nom de l'entreprise est obligatoire.")
        if not logo_path or not Path(logo_path).exists():
            errors.append("Le logo est obligatoire (PNG ou JPG).")
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("entreprise.html", company={**company, **request.form})
        db.save_company({
            "name": name,
            "manager": request.form.get("manager", ""),
            "activity": request.form.get("activity", ""),
            "description": request.form.get("description", ""),
            "phone": request.form.get("phone", ""),
            "whatsapp": request.form.get("whatsapp", ""),
            "email": request.form.get("email", ""),
            "address": request.form.get("address", ""),
            "country": request.form.get("country", "Bénin"),
            "department": request.form.get("department", ""),
            "commune": request.form.get("commune", ""),
            "arrondissement": request.form.get("arrondissement", ""),
            "quartier": request.form.get("quartier", ""),
            "ifu": request.form.get("ifu", ""),
            "rccm": request.form.get("rccm", ""),
            "logo_path": logo_path,
            "primary_color": request.form.get("primary_color", "#17324D"),
            "secondary_color": request.form.get("secondary_color", "#F28C28"),
            "logo_position": request.form.get("logo_position", "left"),
        })
        flash("Entreprise enregistrée. Le logo apparaîtra sur tous les devis PDF.", "success")
        return redirect(url_for("entreprise"))
    return render_template("entreprise.html", company=company)


# ---------- Matériaux ----------
@app.route("/materiaux", methods=["GET", "POST"])
def materiaux():
    if request.method == "POST":
        action = request.form.get("action")
        if action == "add":
            name = (request.form.get("name") or "").strip()
            if name:
                db.add_material({
                    "name": name,
                    "category": request.form.get("category") or "Autres",
                    "unit": request.form.get("unit") or "pièce",
                    "price": request.form.get("price") or 0,
                    "is_brick": request.form.get("is_brick") == "1",
                    "length_cm": request.form.get("length_cm") or None,
                    "width_cm": request.form.get("width_cm") or None,
                    "height_cm": request.form.get("height_cm") or None,
                })
                flash("Matériau ajouté.", "success")
        elif action == "update":
            mid = int(request.form.get("id"))
            db.update_material(mid, {
                "name": request.form.get("name"),
                "category": request.form.get("category"),
                "unit": request.form.get("unit"),
                "price": request.form.get("price") or 0,
                "length_cm": request.form.get("length_cm") or None,
                "width_cm": request.form.get("width_cm") or None,
                "height_cm": request.form.get("height_cm") or None,
            })
            flash("Prix mis à jour.", "success")
        elif action == "delete":
            db.delete_material(int(request.form.get("id")))
            flash("Supprimé.", "success")
        return redirect(url_for("materiaux"))
    mats = db.list_materials()
    return render_template("materiaux.html", materials=mats, units=UNITS)


# ---------- Main-d'œuvre ----------
@app.route("/main-oeuvre", methods=["GET", "POST"])
def main_oeuvre():
    if request.method == "POST":
        action = request.form.get("action")
        if action == "add":
            name = (request.form.get("name") or "").strip()
            if name:
                db.add_labor({
                    "name": name,
                    "description": request.form.get("description", ""),
                    "unit": request.form.get("unit") or "forfait",
                    "price": request.form.get("price") or 0,
                })
                flash("Prestation ajoutée.", "success")
        elif action == "update":
            db.update_labor(int(request.form.get("id")), {
                "name": request.form.get("name"),
                "description": request.form.get("description", ""),
                "unit": request.form.get("unit"),
                "price": request.form.get("price") or 0,
            })
            flash("Mis à jour.", "success")
        elif action == "delete":
            db.delete_labor(int(request.form.get("id")))
            flash("Supprimé.", "success")
        return redirect(url_for("main_oeuvre"))
    return render_template("main_oeuvre.html", labor=db.list_labor(), units=UNITS)


# ---------- Liste devis ----------
@app.route("/devis")
def devis_list():
    search = request.args.get("q", "")
    status = request.args.get("status", "")
    qtype = request.args.get("type", "")
    quotes = db.list_quotes(search=search, status=status, qtype=qtype)
    return render_template("devis_list.html", quotes=quotes, search=search, status=status, qtype=qtype)


# ---------- Nouveau devis ----------
@app.route("/devis/nouveau", methods=["GET", "POST"])
def devis_nouveau():
    ready, _ = company_ready()
    if not ready:
        flash("Configurez d'abord le nom et le logo de votre entreprise.", "error")
        return redirect(url_for("entreprise"))

    if request.method == "POST":
        quote_type = request.form.get("quote_type", "specifique")
        client_name = (request.form.get("client_name") or "").strip()
        title = (request.form.get("title") or "").strip()
        if not client_name or not title:
            flash("Client et objet du devis obligatoires.", "error")
            return render_template(
                "devis_nouveau.html",
                lots=DEFAULT_LOTS,
                categories=SPECIFIC_CATEGORIES,
                form=request.form,
            )
        qid = db.create_quote({
            "quote_type": quote_type,
            "client_name": client_name,
            "client_phone": request.form.get("client_phone", ""),
            "client_whatsapp": request.form.get("client_whatsapp", ""),
            "client_address": request.form.get("client_address", ""),
            "client_email": request.form.get("client_email", ""),
            "title": title,
            "object": title,
            "description": request.form.get("description", ""),
            "site_commune": request.form.get("site_commune", ""),
            "site_arrondissement": request.form.get("site_arrondissement", ""),
            "site_quartier": request.form.get("site_quartier", ""),
            "site_department": request.form.get("site_department", ""),
            "site_address": request.form.get("site_address", ""),
            "validity_days": request.form.get("validity_days") or 30,
            "execution_delay": request.form.get("execution_delay", ""),
            "observations": request.form.get("observations", ""),
        })
        if quote_type == "complet":
            selected = request.form.getlist("lots")
            for i, lot in enumerate(DEFAULT_LOTS):
                if lot["code"] in selected:
                    db.add_lot(qid, lot["code"], lot["title"], i)
        else:
            cat = request.form.get("specific_category") or "Travaux"
            db.add_lot(qid, "LOT", cat, 0)
        flash("Devis créé. Ajoutez maintenant les lignes.", "success")
        return redirect(url_for("devis_detail", qid=qid))

    return render_template(
        "devis_nouveau.html",
        lots=DEFAULT_LOTS,
        categories=SPECIFIC_CATEGORIES,
        form={},
    )


# ---------- Détail / édition devis ----------
@app.route("/devis/<int:qid>", methods=["GET", "POST"])
def devis_detail(qid):
    quote = db.get_quote(qid)
    if not quote:
        flash("Devis introuvable.", "error")
        return redirect(url_for("devis_list"))

    if request.method == "POST":
        action = request.form.get("action")
        if action == "add_line":
            designation = (request.form.get("designation") or "").strip()
            if designation:
                lot_id = request.form.get("lot_id") or None
                if lot_id:
                    lot_id = int(lot_id)
                db.add_line(qid, {
                    "lot_id": lot_id,
                    "line_type": request.form.get("line_type", "material"),
                    "designation": designation,
                    "unit": request.form.get("unit", "unité"),
                    "quantity": request.form.get("quantity") or 1,
                    "unit_price": request.form.get("unit_price") or 0,
                })
                db.recalculate(qid)
                flash("Ligne ajoutée.", "success")
        elif action == "delete_line":
            db.delete_line(int(request.form.get("line_id")))
            db.recalculate(qid)
            flash("Ligne supprimée.", "success")
        elif action == "update_totals":
            db.update_quote(qid, {
                **quote,
                "transport": request.form.get("transport") or 0,
                "divers": request.form.get("divers") or 0,
                "discount": request.form.get("discount") or 0,
                "tva_enabled": request.form.get("tva_enabled") == "1",
                "tva_rate": request.form.get("tva_rate") or 18,
                "status": request.form.get("status") or quote.get("status"),
            })
            db.recalculate(qid)
            flash("Totaux enregistrés.", "success")
        elif action == "delete_quote":
            db.delete_quote(qid)
            flash("Devis supprimé.", "success")
            return redirect(url_for("devis_list"))
        return redirect(url_for("devis_detail", qid=qid))

    lines = db.list_lines(qid)
    lots = db.list_lots(qid)
    materials = db.list_materials()
    labor = db.list_labor()
    return render_template(
        "devis_detail.html",
        quote=quote, lines=lines, lots=lots,
        materials=materials, labor=labor, units=UNITS,
    )


@app.route("/devis/<int:qid>/dupliquer", methods=["POST"])
def devis_dupliquer(qid):
    try:
        new_id = db.duplicate_quote(qid)
        flash("Devis dupliqué.", "success")
        return redirect(url_for("devis_detail", qid=new_id))
    except Exception as e:
        flash(str(e), "error")
        return redirect(url_for("devis_detail", qid=qid))


@app.route("/devis/<int:qid>/avenant", methods=["POST"])
def devis_avenant(qid):
    try:
        new_id = db.create_avenant(qid)
        flash("Avenant créé (devis original conservé).", "success")
        return redirect(url_for("devis_detail", qid=new_id))
    except Exception as e:
        flash(str(e), "error")
        return redirect(url_for("devis_detail", qid=qid))


@app.route("/devis/<int:qid>/pdf")
def devis_pdf(qid):
    ready, company = company_ready()
    if not ready:
        flash("Nom et logo de l'entreprise obligatoires pour le PDF.", "error")
        return redirect(url_for("entreprise"))
    quote = db.get_quote(qid)
    if not quote:
        flash("Devis introuvable.", "error")
        return redirect(url_for("devis_list"))
    lines = db.list_lines(qid)
    lots = db.list_lots(qid)
    pdf_bytes = generate_quote_pdf(company, quote, lines, lots)
    return send_file(
        BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"Devis_{quote.get('number', 'BTP')}.pdf",
    )


# ---------- Serve logo ----------
@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_file(UPLOAD_DIR / filename)


if __name__ == "__main__":
    db.init_db()
    print("Devis BTP — http://127.0.0.1:5000")
    app.run(debug=True, host="127.0.0.1", port=5000)

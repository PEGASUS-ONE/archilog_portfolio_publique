from flask import render_template, Blueprint, redirect, url_for, send_file, flash, jsonify
import archilog.models as models
import archilog.services as services
from io import BytesIO, StringIO
from flask_wtf import FlaskForm
from wtforms import StringField, DecimalField, SelectField, SubmitField, FileField
from wtforms.validators import DataRequired, NumberRange
from flask_httpauth import HTTPBasicAuth
from werkzeug.security import generate_password_hash, check_password_hash
import logging

# Initialisation de l'application et de l'authentification
web_ui = Blueprint("web_ui", __name__, url_prefix="/")
auth = HTTPBasicAuth()

# Utilisateurs avec rôles
users = {
    "Freddy": {"password": generate_password_hash("hello"), "role": "user"},
    "Val": {"password": generate_password_hash("Lav"), "role": "admin"}
}

@auth.verify_password
def verify_password(username, password):
    if username in users and check_password_hash(users[username]["password"], password):
        return username

@auth.get_user_roles
def get_user_roles(username):
    return users[username]["role"]

# Routes protégées
@web_ui.route('/')
@auth.login_required
def index():
    entries = models.get_all_entries()
    return render_template('index.html', entries=entries)

@web_ui.route('/admin')
@auth.login_required(role="admin")
def admins_only():
    return jsonify(message=f"Hello {auth.current_user()}, you are an admin!")

@web_ui.route('/create', methods=['GET', 'POST'])
@auth.login_required(role="admin")
def create():
    form = EntryForm()
    if form.validate_on_submit():
        name = form.name.data
        amount = form.amount.data
        category = form.category.data
        models.create_entry(name, amount, category)
        logging.info(f"Nouvelle entrée créée : {name}, {amount}€, catégorie {category}")
        flash("Entrée créée avec succès", "success")
        return redirect(url_for('web_ui.index'))
    return render_template('create.html', form=form)

@web_ui.route('/update/<uuid:id>', methods=['GET', 'POST'])
@auth.login_required(role="admin")
def update(id):
    entry = models.get_entry(id)
    if not entry:
        logging.warning(f"Tentative de mise à jour d'une entrée inexistante : {id}")
        flash("Entrée introuvable", "error")
        return redirect(url_for('web_ui.index'))

    form = EntryForm(obj=entry)
    if form.validate_on_submit():
        models.update_entry(id, form.name.data, form.amount.data, form.category.data)
        logging.info(f"Entrée mise à jour : {id} -> {form.name.data}, {form.amount.data}€, catégorie {form.category.data}")
        flash("Entrée mise à jour avec succès", "success")
        return redirect(url_for('web_ui.index'))
    return render_template('update.html', form=form, entry=entry)

@web_ui.route('/delete/<uuid:id>', methods=['POST'])
@auth.login_required(role="admin")
def delete(id):
    entry = models.get_entry(id)
    if entry:
        models.delete_entry(id)
        logging.info(f"Entrée supprimée : {id}")
        flash("Entrée supprimée avec succès", "success")
    else:
        logging.warning(f"Tentative de suppression d'une entrée inexistante : {id}")
        flash("Entrée introuvable", "error")
    return redirect(url_for('web_ui.index'))

@web_ui.route('/export', methods=['GET'])
@auth.login_required(role="admin")
def export():
    logging.info("Exportation des données au format CSV demandée")
    csv_data = services.export_to_csv().getvalue()
    byte_data = csv_data.encode('utf-8')
    buffer = BytesIO(byte_data)
    return send_file(buffer, as_attachment=True, download_name="export.csv", mimetype="text/csv")

@web_ui.route('/import', methods=['GET', 'POST'])
@auth.login_required(role="admin")
def import_csv():
    form = ImportCSVForm()
    if form.validate_on_submit():
        file = form.csv_file.data
        file_content = file.stream.read().decode('utf-8')
        csv_file = StringIO(file_content)
        services.import_from_csv(csv_file)
        logging.info(f"Importation d'un fichier CSV ({file.filename}) réussie")
        flash("Importation réussie", "success")
        return redirect(url_for('web_ui.index'))
    logging.warning("Échec de l'importation : fichier invalide ou erreur de validation")
    return render_template('import.html', form=form)

@web_ui.errorhandler(500)
def handle_internal_error(error):
    flash("Erreur interne du serveur", "error")
    logging.exception(error)
    return redirect(url_for("web_ui.index"))

# Formulaires
class EntryForm(FlaskForm):
    name = StringField("Nom", validators=[DataRequired()])
    amount = DecimalField("Montant", validators=[DataRequired(), NumberRange(min=0)], places=2)
    category = SelectField("Catégorie", choices=[
        ("none", "Aucune"), ("food", "Alimentation"), ("rent", "Loyer"),
        ("transportation", "Transports"), ("leisure & vacation", "Loisir et Vacances"),
        ("clothing", "Habillement"), ("public services", "Services publics"),
        ("health care", "Soins de santé"), ("savings", "Épargne"), ("other", "Autre")
    ])
    submit = SubmitField("Enregistrer")

class ImportCSVForm(FlaskForm):
    csv_file = FileField("Fichier CSV", validators=[DataRequired()])
    submit = SubmitField("Importer")

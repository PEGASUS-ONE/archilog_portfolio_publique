from functools import wraps

from flask import abort, Blueprint, request, jsonify, send_file
import archilog.models as models
import archilog.services as services
from pydantic import BaseModel, Field
from spectree import SpecTree, SecurityScheme, BaseFile
from flask_httpauth import HTTPTokenAuth
import io

spec = SpecTree(
    "flask",
    security_schemes=[
        SecurityScheme(
            name="bearer_token",
            data={"type": "http", "scheme": "bearer"}
        )
    ],
    security=[{"bearer_token": []}]
)

def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            user = auth.current_user()
            if user["role"] not in roles:
                return abort(403, description="Accès refusé : rôle insuffisant")
            return f(*args, **kwargs)
        return wrapper
    return decorator

api_bp = Blueprint('api', __name__, url_prefix='/api')

class EntryData(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    amount: float = Field(..., gt=0)
    category: str = Field(..., min_length=1, max_length=50)

class File(BaseModel):
    file: BaseFile

auth = HTTPTokenAuth(scheme='Bearer')

#Tokens/login
VALID_TOKENS = {
    "secret-token-123": "admin",
    "user-token-456": "user"
}

@auth.verify_token
def verify_token(token):
    if token in VALID_TOKENS:
        return {"token": token, "role": VALID_TOKENS[token]}
    return None

@api_bp.route('/entries', methods=['GET'])
@auth.login_required
@role_required("admin", "user")
@spec.validate(tags=["api"])
def get_entries():
    entries = models.get_all_entries()
    return jsonify([entry.__dict__ for entry in entries])

@api_bp.route('/entries/<uuid:id>', methods=['GET'])
@auth.login_required
@role_required("admin")
@spec.validate(tags=["api"])
def get_entry(id):
    try:
        entry = models.get_entry(id)
        return jsonify(entry.__dict__)
    except Exception as e:
        return jsonify({'error': str(e)}), 404

@api_bp.route('/entries', methods=['POST'])
@spec.validate(json=EntryData, tags=["api"])
@auth.login_required
@role_required("admin")
def create_entry():
    data = request.get_json()
    name = data.get('name')
    amount = data.get('amount')
    category = data.get('category')
    if not name or amount is None:
        return jsonify({'error': 'Missing required fields'}), 400
    models.create_entry(name, amount, category)
    return jsonify({'message': 'Entry created successfully'}), 201

@api_bp.route('/entries/<uuid:id>', methods=['PUT'])
@spec.validate(json=EntryData, tags=["api"])
@auth.login_required
@role_required("admin")
def update_entry(id):
    data = request.get_json()
    name = data.get('name')
    amount = data.get('amount')
    category = data.get('category')
    try:
        models.update_entry(id, name, amount, category)
        return jsonify({'message': 'Entry updated successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 404

@api_bp.route('/entries/<uuid:id>', methods=['DELETE'])
@auth.login_required
@role_required("admin")
@spec.validate(tags=["api"])
def delete_entry(id):
    try:
        models.delete_entry(id)
        return jsonify({'message': 'Entry deleted successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 404

@api_bp.route('/entries/export', methods=['GET'])
@auth.login_required
@role_required("admin")
@spec.validate(tags=["api"])
def export_entries():
    csv_data = services.export_to_csv()
    csv_data.seek(0)
    return send_file(io.BytesIO(csv_data.getvalue().encode()), mimetype='text/csv', as_attachment=True, download_name='entries.csv')

@api_bp.route('/entries/import', methods=['POST'])
@auth.login_required
@role_required("admin")
@spec.validate(tags=["api"])
def import_entries(form: File):
    uploaded_file = form.file
    if not uploaded_file:
        return jsonify({'error': 'Aucun fichier reçu'}), 400
    try:
        csv_content = uploaded_file.read().decode('utf-8')
        services.import_from_csv(io.StringIO(csv_content))
        return jsonify({'message': 'Importation réussie'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


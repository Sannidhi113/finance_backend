from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from app import db
from app.models.user import User, Role
from app.middleware.access_control import require_active_user

auth_bp = Blueprint('auth', __name__)

# ---------- helpers ----------
def _validate_fields(data, *fields):
    missing = [f for f in fields if not data.get(f)]
    return missing

# ---------- routes ----------

@auth_bp.route('/register', methods=['POST'])
def register():
    """
    Public: register a new user (defaults to viewer role).
    Only admins can elevate roles; see PATCH /api/users/<id>.
    """
    data = data = request.get_json(silent=True) or {}
    missing = _validate_fields(data, 'username', 'email', 'password')
    if missing:
        return jsonify({'error': f"Missing required fields: {', '.join(missing)}"}), 400

    if User.query.filter_by(username=data['username']).first():
        return jsonify({'error': 'Username already taken'}), 409
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'error': 'Email already registered'}), 409

    user = User(
        username=data['username'],
        email=data['email'],
        role=Role.VIEWER
    )
    user.set_password(data['password'])
    db.session.add(user)
    db.session.commit()

    token = create_access_token(identity=user.id)
    return jsonify({'message': 'User registered successfully', 'token': token, 'user': user.to_dict()}), 201


@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json(silent=True) or {}
    missing = _validate_fields(data, 'username', 'password')
    if missing:
        return jsonify({'error': f"Missing required fields: {', '.join(missing)}"}), 400

    user = User.query.filter_by(username=data['username']).first()
    if not user or not user.check_password(data['password']):
        return jsonify({'error': 'Invalid username or password'}), 401
    if not user.is_active:
        return jsonify({'error': 'Account is deactivated. Contact an administrator.'}), 403

    token = create_access_token(identity=user.id)
    return jsonify({'token': token, 'user': user.to_dict()}), 200


@auth_bp.route('/me', methods=['GET'])
@require_active_user
def me():
    from flask_jwt_extended import get_jwt_identity
    user = User.query.get(get_jwt_identity())
    return jsonify(user.to_dict()), 200

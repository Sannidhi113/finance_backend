from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity
from app import db
from app.models.user import User, Role
from app.middleware.access_control import require_admin, require_active_user

users_bp = Blueprint('users', __name__)

# ---------- List all users (admin only) ----------
@users_bp.route('/', methods=['GET'])
@require_admin
def list_users():
    page     = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    role     = request.args.get('role')
    active   = request.args.get('is_active')

    query = User.query
    if role in Role.ALL_ROLES:
        query = query.filter_by(role=role)
    if active is not None:
        query = query.filter_by(is_active=(active.lower() == 'true'))

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    return jsonify({
        'users': [u.to_dict() for u in pagination.items],
        'total': pagination.total,
        'page':  pagination.page,
        'pages': pagination.pages,
    }), 200


# ---------- Get single user (admin only) ----------
@users_bp.route('/<int:user_id>', methods=['GET'])
@require_admin
def get_user(user_id):
    user = User.query.get_or_404(user_id, description='User not found')
    return jsonify(user.to_dict()), 200


# ---------- Update role / status (admin only) ----------
@users_bp.route('/<int:user_id>', methods=['PATCH'])
@require_admin
def update_user(user_id):
    current_id = get_jwt_identity()
    user = User.query.get_or_404(user_id, description='User not found')

    data = request.get_json(silent=True) or {}

    if 'role' in data:
        if data['role'] not in Role.ALL_ROLES:
            return jsonify({'error': f"Invalid role. Choose from: {Role.ALL_ROLES}"}), 400
        user.role = data['role']

    if 'is_active' in data:
        if user.id == current_id and data['is_active'] is False:
            return jsonify({'error': 'You cannot deactivate your own account'}), 400
        user.is_active = bool(data['is_active'])

    db.session.commit()
    return jsonify({'message': 'User updated', 'user': user.to_dict()}), 200


# ---------- Delete user (admin only, soft via is_active) ----------
@users_bp.route('/<int:user_id>', methods=['DELETE'])
@require_admin
def delete_user(user_id):
    current_id = get_jwt_identity()
    user = User.query.get_or_404(user_id, description='User not found')
    if user.id == current_id:
        return jsonify({'error': 'You cannot delete your own account'}), 400
    user.is_active = False
    db.session.commit()
    return jsonify({'message': 'User deactivated successfully'}), 200

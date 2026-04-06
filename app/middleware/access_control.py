from functools import wraps
from flask import jsonify
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from app.models.user import User, Role

def _get_current_user():
    user_id = get_jwt_identity()
    return User.query.get(user_id)

def require_active_user(fn):
    """Ensures the JWT holder is an active user."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        user = _get_current_user()
        if not user or not user.is_active:
            return jsonify({'error': 'Account is inactive or not found'}), 403
        return fn(*args, **kwargs)
    return wrapper

def require_role(*roles):
    """
    Factory decorator: only allows users whose role is in `roles`.
    Usage: @require_role(Role.ADMIN) or @require_role(Role.ANALYST, Role.ADMIN)
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            user = _get_current_user()
            if not user or not user.is_active:
                return jsonify({'error': 'Account is inactive or not found'}), 403
            if user.role not in roles:
                return jsonify({
                    'error': 'Access denied',
                    'required_roles': list(roles),
                    'your_role': user.role
                }), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator

# Convenience shortcuts
require_admin   = require_role(Role.ADMIN)
require_analyst = require_role(Role.ANALYST, Role.ADMIN)
require_viewer  = require_role(Role.VIEWER, Role.ANALYST, Role.ADMIN)

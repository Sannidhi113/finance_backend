from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity
from datetime import datetime
from app import db
from app.models.record import FinancialRecord, RecordType
from app.middleware.access_control import require_analyst, require_viewer, require_admin

records_bp = Blueprint('records', __name__)

# ---------- helpers ----------
def _parse_date(s):
    try:
        return datetime.strptime(s, '%Y-%m-%d').date()
    except (ValueError, TypeError):
        return None

def _validate_record_data(data, partial=False):
    errors = []
    if not partial or 'amount' in data:
        try:
            v = float(data.get('amount', 0))
            if v <= 0:
                errors.append('amount must be a positive number')
        except (TypeError, ValueError):
            errors.append('amount must be a valid number')

    if not partial or 'type' in data:
        if data.get('type') not in RecordType.ALL:
            errors.append(f"type must be one of {RecordType.ALL}")

    if not partial or 'category' in data:
        if not data.get('category', '').strip():
            errors.append('category is required')

    if not partial or 'date' in data:
        if not _parse_date(data.get('date')):
            errors.append('date must be in YYYY-MM-DD format')

    if not partial and not all([data.get('amount'), data.get('type'), data.get('category'), data.get('date')]):
        missing = [f for f in ['amount', 'type', 'category', 'date'] if not data.get(f)]
        errors += [f'{f} is required' for f in missing if f'{f} is required' not in errors]

    return errors

# ---------- List records ----------
@records_bp.route('/', methods=['GET'])
@require_viewer
def list_records():
    page     = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    r_type   = request.args.get('type')
    category = request.args.get('category')
    date_from = request.args.get('date_from')
    date_to   = request.args.get('date_to')

    query = FinancialRecord.query.filter_by(is_deleted=False)

    if r_type in RecordType.ALL:
        query = query.filter_by(type=r_type)
    if category:
        query = query.filter(FinancialRecord.category.ilike(f'%{category}%'))
    if date_from and _parse_date(date_from):
        query = query.filter(FinancialRecord.date >= _parse_date(date_from))
    if date_to and _parse_date(date_to):
        query = query.filter(FinancialRecord.date <= _parse_date(date_to))

    query = query.order_by(FinancialRecord.date.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'records': [r.to_dict() for r in pagination.items],
        'total':   pagination.total,
        'page':    pagination.page,
        'pages':   pagination.pages,
    }), 200

# ---------- Get single record ----------
@records_bp.route('/<int:record_id>', methods=['GET'])
@require_viewer
def get_record(record_id):
    record = FinancialRecord.query.filter_by(id=record_id, is_deleted=False).first_or_404(
        description='Record not found')
    return jsonify(record.to_dict()), 200

# ---------- Create record (analyst + admin) ----------
@records_bp.route('/', methods=['POST'])
@require_analyst
def create_record():
    data = request.get_json(silent=True) or {}
    errors = _validate_record_data(data)
    if errors:
        return jsonify({'errors': errors}), 400

    record = FinancialRecord(
        amount=float(data['amount']),
        type=data['type'],
        category=data['category'].strip(),
        date=_parse_date(data['date']),
        notes=data.get('notes', '').strip() or None,
        created_by=get_jwt_identity()
    )
    db.session.add(record)
    db.session.commit()
    return jsonify({'message': 'Record created', 'record': record.to_dict()}), 201

# ---------- Update record (analyst + admin) ----------
@records_bp.route('/<int:record_id>', methods=['PUT'])
@require_analyst
def update_record(record_id):
    record = FinancialRecord.query.filter_by(id=record_id, is_deleted=False).first_or_404(
        description='Record not found')
    data = request.get_json(silent=True) or {}
    errors = _validate_record_data(data, partial=True)
    if errors:
        return jsonify({'errors': errors}), 400

    if 'amount'   in data: record.amount   = float(data['amount'])
    if 'type'     in data: record.type     = data['type']
    if 'category' in data: record.category = data['category'].strip()
    if 'date'     in data: record.date     = _parse_date(data['date'])
    if 'notes'    in data: record.notes    = data['notes']

    db.session.commit()
    return jsonify({'message': 'Record updated', 'record': record.to_dict()}), 200

# ---------- Delete record (admin only, soft delete) ----------
@records_bp.route('/<int:record_id>', methods=['DELETE'])
@require_admin
def delete_record(record_id):
    record = FinancialRecord.query.filter_by(id=record_id, is_deleted=False).first_or_404(
        description='Record not found')
    record.is_deleted = True
    db.session.commit()
    return jsonify({'message': 'Record deleted successfully'}), 200

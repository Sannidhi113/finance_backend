from flask import Blueprint, request, jsonify
from sqlalchemy import func, extract
from datetime import datetime, date, timedelta
from app import db
from app.models.record import FinancialRecord, RecordType
from app.middleware.access_control import require_viewer, require_analyst

dashboard_bp = Blueprint('dashboard', __name__)

def _active_records():
    return FinancialRecord.query.filter_by(is_deleted=False)

# ---------- Overall summary ----------
@dashboard_bp.route('/summary', methods=['GET'])
@require_viewer
def summary():
    """Total income, expenses, and net balance."""
    rows = (
        db.session.query(FinancialRecord.type, func.sum(FinancialRecord.amount))
        .filter_by(is_deleted=False)
        .group_by(FinancialRecord.type)
        .all()
    )
    totals = {r[0]: float(r[1]) for r in rows}
    income  = totals.get(RecordType.INCOME, 0.0)
    expense = totals.get(RecordType.EXPENSE, 0.0)
    return jsonify({
        'total_income':   income,
        'total_expenses': expense,
        'net_balance':    round(income - expense, 2),
    }), 200

# ---------- Category-wise totals ----------
@dashboard_bp.route('/by-category', methods=['GET'])
@require_viewer
def by_category():
    """Breakdown of totals per category (optionally filter by type)."""
    r_type = request.args.get('type')
    query = (
        db.session.query(
            FinancialRecord.category,
            FinancialRecord.type,
            func.sum(FinancialRecord.amount).label('total')
        )
        .filter_by(is_deleted=False)
    )
    if r_type in RecordType.ALL:
        query = query.filter(FinancialRecord.type == r_type)
    rows = query.group_by(FinancialRecord.category, FinancialRecord.type).all()
    return jsonify([{'category': r[0], 'type': r[1], 'total': float(r[2])} for r in rows]), 200

# ---------- Monthly trend ----------
@dashboard_bp.route('/monthly-trend', methods=['GET'])
@require_analyst
def monthly_trend():
    """Aggregated income and expense totals per month for a given year."""
    year = request.args.get('year', datetime.utcnow().year, type=int)
    rows = (
        db.session.query(
            extract('month', FinancialRecord.date).label('month'),
            FinancialRecord.type,
            func.sum(FinancialRecord.amount).label('total')
        )
        .filter(
            FinancialRecord.is_deleted == False,
            extract('year', FinancialRecord.date) == year
        )
        .group_by('month', FinancialRecord.type)
        .order_by('month')
        .all()
    )
    # Build month-indexed dict
    months = {i: {'month': i, 'income': 0.0, 'expense': 0.0} for i in range(1, 13)}
    for r in rows:
        m = int(r[0])
        months[m][r[1]] = float(r[2])
    monthly = [{'month': v['month'], 'income': v['income'], 'expense': v['expense'],
                'net': round(v['income'] - v['expense'], 2)} for v in months.values()]
    return jsonify({'year': year, 'monthly_trend': monthly}), 200

# ---------- Weekly trend ----------
@dashboard_bp.route('/weekly-trend', methods=['GET'])
@require_analyst
def weekly_trend():
    """Totals for the past N weeks (default 8)."""
    weeks = request.args.get('weeks', 8, type=int)
    cutoff = date.today() - timedelta(weeks=weeks)
    rows = (
        db.session.query(
            extract('year', FinancialRecord.date).label('year'),
            extract('week', FinancialRecord.date).label('week'),
            FinancialRecord.type,
            func.sum(FinancialRecord.amount).label('total')
        )
        .filter(FinancialRecord.is_deleted == False, FinancialRecord.date >= cutoff)
        .group_by('year', 'week', FinancialRecord.type)
        .order_by('year', 'week')
        .all()
    )
    # Aggregate
    agg = {}
    for r in rows:
        key = (int(r[0]), int(r[1]))
        if key not in agg:
            agg[key] = {'year': key[0], 'week': key[1], 'income': 0.0, 'expense': 0.0}
        agg[key][r[2]] = float(r[3])
    result = [{'year': v['year'], 'week': v['week'], 'income': v['income'],
               'expense': v['expense'], 'net': round(v['income'] - v['expense'], 2)}
              for v in agg.values()]
    return jsonify({'weeks': weeks, 'weekly_trend': result}), 200

# ---------- Recent activity ----------
@dashboard_bp.route('/recent', methods=['GET'])
@require_viewer
def recent_activity():
    """Latest N records (default 10)."""
    limit = min(request.args.get('limit', 10, type=int), 50)
    records = (
        _active_records()
        .order_by(FinancialRecord.created_at.desc())
        .limit(limit)
        .all()
    )
    return jsonify([r.to_dict() for r in records]), 200

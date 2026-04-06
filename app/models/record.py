from datetime import datetime
from app import db

class RecordType:
    INCOME  = 'income'
    EXPENSE = 'expense'
    ALL     = [INCOME, EXPENSE]

class FinancialRecord(db.Model):
    __tablename__ = 'financial_records'

    id          = db.Column(db.Integer, primary_key=True)
    amount      = db.Column(db.Numeric(15, 2), nullable=False)
    type        = db.Column(db.String(10), nullable=False)           # income | expense
    category    = db.Column(db.String(50), nullable=False)
    date        = db.Column(db.Date, nullable=False)
    notes       = db.Column(db.Text, nullable=True)
    is_deleted  = db.Column(db.Boolean, default=False, nullable=False)  # soft-delete
    created_by  = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at  = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id':         self.id,
            'amount':     float(self.amount),
            'type':       self.type,
            'category':   self.category,
            'date':       self.date.isoformat(),
            'notes':      self.notes,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
        }

    def __repr__(self):
        return f'<FinancialRecord {self.type} {self.amount} [{self.category}]>'

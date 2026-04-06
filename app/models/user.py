from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from app import db

class Role:
    VIEWER  = 'viewer'   # Can only view dashboard data
    ANALYST = 'analyst'  # Can view records and access insights
    ADMIN   = 'admin'    # Full management access

    ALL_ROLES = [VIEWER, ANALYST, ADMIN]

class User(db.Model):
    __tablename__ = 'users'

    id         = db.Column(db.Integer, primary_key=True)
    username   = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email      = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password   = db.Column(db.String(255), nullable=False)
    role       = db.Column(db.String(20), nullable=False, default=Role.VIEWER)
    is_active  = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationship: records created by this user
    records = db.relationship('FinancialRecord', backref='creator', lazy='dynamic',
                              foreign_keys='FinancialRecord.created_by')

    def set_password(self, raw_password):
        self.password = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password, raw_password)

    def to_dict(self):
        return {
            'id':         self.id,
            'username':   self.username,
            'email':      self.email,
            'role':       self.role,
            'is_active':  self.is_active,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
        }

    def __repr__(self):
        return f'<User {self.username} [{self.role}]>'

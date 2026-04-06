from app import db
from app.models.user import User, Role

def seed_admin():
    """Creates a default admin user if no admin exists."""
    if User.query.filter_by(role=Role.ADMIN).first():
        return  # Already seeded
    admin = User(
        username='admin',
        email='admin@financeapp.local',
        role=Role.ADMIN,
        is_active=True
    )
    admin.set_password('Admin@1234')
    db.session.add(admin)
    db.session.commit()
    print('[seed] Default admin created: username=admin / password=Admin@1234')

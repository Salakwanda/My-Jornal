from app import create_app
from app.extensions import db
from app.models import User, Emotion, Setup

app = create_app()

with app.app_context():
    db.create_all()

    if not User.query.filter_by(username='admin').first():
        u = User(username='admin')
        u.set_password('password')
        db.session.add(u)

    # Seed some emotions
    for e in ['Calm', 'Anxious', 'Confident', 'Overconfident', 'Frustrated']:
        if not Emotion.query.filter_by(name=e).first():
            db.session.add(Emotion(name=e))

    # Seed example setups
    for s in ['Breakout', 'Pullback', 'Trend-follow']:
        if not Setup.query.filter_by(name=s).first():
            db.session.add(Setup(name=s))

    db.session.commit()
    print('Database initialized with default user (admin/password) and sample data.')

import click
from flask import current_app
from .extensions import db
from .models import User, Emotion, Setup
from datetime import datetime


def register_commands(app):
    @app.cli.command('init-db')
    def init_db():
        """Create database tables."""
        click.echo('Creating database tables...')
        db.create_all()
        click.echo('Tables created.')

    @app.cli.command('seed-data')
    def seed_data():
        """Seed default user, emotions, and setups."""
        click.echo('Seeding data...')
        if not User.query.filter_by(username='admin').first():
            u = User(username='admin')
            u.set_password('password')
            db.session.add(u)

        for e in ['Calm', 'Anxious', 'Confident', 'Overconfident', 'Frustrated']:
            if not Emotion.query.filter_by(name=e).first():
                db.session.add(Emotion(name=e))

        for s in ['Breakout', 'Pullback', 'Trend-follow']:
            if not Setup.query.filter_by(name=s).first():
                db.session.add(Setup(name=s))

        db.session.commit()
        click.echo('Seeding completed.')

    @app.cli.command('drop-db')
    def drop_db():
        """Drop all database tables. USE WITH CAUTION."""
        click.confirm('Are you sure you want to drop the database tables?', abort=True)
        db.drop_all()
        click.echo('Dropped all tables.')

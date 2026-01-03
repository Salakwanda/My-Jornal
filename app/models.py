from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from .extensions import db, login_manager


class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


class Emotion(db.Model):
    __tablename__ = 'emotions'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False, unique=True)


class Setup(db.Model):
    __tablename__ = 'setups'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.String(255))


from sqlalchemy import CheckConstraint, event

class Trade(db.Model):
    __tablename__ = 'trades'
    __table_args__ = (
        CheckConstraint('risk_pct > 0', name='ck_risk_positive'),
        CheckConstraint("direction IN ('Buy', 'Sell')", name='ck_direction'),
        CheckConstraint("result IN ('Win','Loss','Break-even') OR result IS NULL", name='ck_result'),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    pair = db.Column(db.String(20), nullable=False)
    direction = db.Column(db.String(4), nullable=False)  # Buy or Sell
    setup_id = db.Column(db.Integer, db.ForeignKey('setups.id'))
    session = db.Column(db.String(20))  # Asia, London, New York

    # Before trade
    entry_price = db.Column(db.Float, nullable=False)
    stop_loss = db.Column(db.Float, nullable=False)
    take_profit = db.Column(db.Float, nullable=False)
    risk_pct = db.Column(db.Float, nullable=False)
    emotion_before_id = db.Column(db.Integer, db.ForeignKey('emotions.id'))

    # During trade
    actual_entry = db.Column(db.Float)
    notes = db.Column(db.Text)
    emotion_during_id = db.Column(db.Integer, db.ForeignKey('emotions.id'))
    followed_plan = db.Column(db.Boolean)

    # After trade (review)
    exit_price = db.Column(db.Float)
    result = db.Column(db.String(20))  # Win/Loss/Break-even
    pl = db.Column(db.Float)
    r_multiple = db.Column(db.Float)
    rules_followed = db.Column(db.Boolean)
    emotion_after_id = db.Column(db.Integer, db.ForeignKey('emotions.id'))
    lesson = db.Column(db.String(255))

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    closed_at = db.Column(db.DateTime)

    # relationships
    user = db.relationship('User', backref='trades')
    setup = db.relationship('Setup')
    emotion_before = db.relationship('Emotion', foreign_keys=[emotion_before_id])
    emotion_during = db.relationship('Emotion', foreign_keys=[emotion_during_id])
    emotion_after = db.relationship('Emotion', foreign_keys=[emotion_after_id])

    @staticmethod
    def _compute_pl_and_r(trade):
        """Compute P/L and R multiple when trade has been closed."""
        if trade.exit_price is None:
            return
        if trade.entry_price is None or trade.stop_loss is None:
            return
        risk_amount = abs(trade.entry_price - trade.stop_loss)
        if risk_amount == 0:
            trade.pl = None
            trade.r_multiple = None
            return

        if trade.direction == 'Buy':
            trade.pl = trade.exit_price - trade.entry_price
        else:
            trade.pl = trade.entry_price - trade.exit_price

        # R multiple is profit / risk
        trade.r_multiple = round((trade.pl / risk_amount), 2) if trade.pl is not None else None

        # Set result based on pl
        if trade.pl is None:
            trade.result = None
        elif abs(trade.pl) < 1e-9:
            trade.result = 'Break-even'
        elif trade.pl > 0:
            trade.result = 'Win'
        else:
            trade.result = 'Loss'


# Event listeners to enforce validation and auto-calculations
@event.listens_for(Trade, 'before_insert')
def before_insert(mapper, connection, target):
    # Basic validations
    if target.risk_pct is None or target.risk_pct <= 0:
        raise ValueError('risk_pct must be positive')
    if target.entry_price is None or target.stop_loss is None or target.take_profit is None:
        raise ValueError('entry_price, stop_loss and take_profit are required')
    if target.direction not in ('Buy', 'Sell'):
        raise ValueError("direction must be 'Buy' or 'Sell'")

    # Auto compute pl and r when exit_price provided
    Trade._compute_pl_and_r(target)


@event.listens_for(Trade, 'before_update')
def before_update(mapper, connection, target):
    # Basic validations
    if target.risk_pct is not None and target.risk_pct <= 0:
        raise ValueError('risk_pct must be positive')

    # Auto compute pl and r when exit_price present
    Trade._compute_pl_and_r(target)

    # If trade has exit_price and not closed_at, set closed_at
    if target.exit_price and not target.closed_at:
        target.closed_at = datetime.utcnow()

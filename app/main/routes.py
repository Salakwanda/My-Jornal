from flask import render_template
from flask_login import login_required, current_user
from . import main_bp
from ..models import Trade


@main_bp.route('/')
@login_required
def dashboard():
    trades = Trade.query.filter_by(user_id=current_user.id).all()
    total = len(trades)
    wins = len([t for t in trades if t.result == 'Win'])
    win_rate = round((wins / total) * 100, 2) if total > 0 else 0.0
    avg_r = round(sum([t.r_multiple or 0 for t in trades]) / total, 2) if total > 0 else 0.0
    return render_template('main/dashboard.html', total=total, win_rate=win_rate, avg_r=avg_r, trades=trades)

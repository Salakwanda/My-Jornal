from flask import render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from . import trades_bp
from ..models import Trade, Setup, Emotion
from ..extensions import db
from ..ai.helper import evaluate_trade


@trades_bp.route('/')
@login_required
def index():
    trades = Trade.query.filter_by(user_id=current_user.id).order_by(Trade.created_at.desc()).all()
    return render_template('trades/index.html', trades=trades)


@trades_bp.route('/new', methods=['GET', 'POST'])
@login_required
def create_trade():
    if request.method == 'POST':
        # Basic validation
        data = request.form
        required = ['pair', 'direction', 'entry_price', 'stop_loss', 'take_profit', 'risk_pct']
        for r in required:
            if not data.get(r):
                flash(f'Missing required field: {r}', 'danger')
                return redirect(url_for('trades.create_trade'))

        try:
            entry = float(data['entry_price'])
            sl = float(data['stop_loss'])
            tp = float(data['take_profit'])
            risk = float(data['risk_pct'])
        except ValueError:
            flash('Price fields must be numbers', 'danger')
            return redirect(url_for('trades.create_trade'))

        # R:R calculation (absolute reward / risk)
        risk_amount = abs(entry - sl)
        reward = abs(tp - entry)
        r_ratio = round(reward / risk_amount, 2) if risk_amount > 0 else 0.0

        trade = Trade(
            user_id=current_user.id,
            pair=data['pair'],
            direction=data['direction'],
            entry_price=entry,
            stop_loss=sl,
            take_profit=tp,
            risk_pct=risk,
            session=data.get('session'),
            setup_id=None
        )
        db.session.add(trade)
        db.session.commit()

        # Evaluate using AI helper
        ai_card = evaluate_trade(trade)
        flash('Trade created', 'success')
        return redirect(url_for('trades.index'))

    emotions = Emotion.query.all()
    sessions = ['Asia', 'London', 'New York']
    return render_template('trades/form.html', emotions=emotions, sessions=sessions)


@trades_bp.route('/preview', methods=['POST'])
@login_required
def preview():
    data = request.get_json() or {}
    # Create a transient Trade-like object for evaluation
    trade = Trade(
        user_id=current_user.id,
        pair=data.get('pair'),
        direction=data.get('direction'),
        entry_price=float(data.get('entry_price')) if data.get('entry_price') else None,
        stop_loss=float(data.get('stop_loss')) if data.get('stop_loss') else None,
        take_profit=float(data.get('take_profit')) if data.get('take_profit') else None,
        risk_pct=float(data.get('risk_pct')) if data.get('risk_pct') else None,
        session=data.get('session')
    )
    ai = evaluate_trade(trade)
    return jsonify(ai)


@trades_bp.route('/<int:trade_id>')
@login_required
def detail(trade_id):
    trade = Trade.query.get_or_404(trade_id)
    ai = evaluate_trade(trade)
    return render_template('trades/detail.html', trade=trade, ai=ai)


@trades_bp.route('/<int:trade_id>/delete', methods=['POST'])
@login_required
def delete_trade(trade_id):
    trade = Trade.query.get_or_404(trade_id)
    if trade.user_id != current_user.id:
        flash('Not authorized', 'danger')
        return redirect(url_for('trades.index'))
    db.session.delete(trade)
    db.session.commit()
    flash('Trade deleted', 'info')
    return redirect(url_for('trades.index'))

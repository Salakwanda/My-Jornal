from math import isfinite
from collections import defaultdict
from ..models import Trade


def compliance_checks(trade):
    issues = []
    score = 100

    if trade.risk_pct <= 0:
        issues.append('Risk percentage must be positive')
        score -= 30

    # R:R validation
    risk_amount = abs(trade.entry_price - trade.stop_loss) if trade.entry_price and trade.stop_loss else None
    reward = abs(trade.take_profit - trade.entry_price) if trade.take_profit and trade.entry_price else None
    if not risk_amount or not reward or risk_amount == 0:
        issues.append('Invalid stop loss or take profit')
        score -= 40
    else:
        rr = reward / risk_amount
        if rr < 1:  # weak reward
            issues.append('R:R less than 1')
            score -= 10

    if trade.session not in ('Asia', 'London', 'New York', None):
        issues.append('Unknown session')
        score -= 10

    return max(0, score), issues


def historical_stats(trade, db_session):
    # Search similar trades by setup name (if setup exists), session, direction, and R:R range
    query = Trade.query.filter(Trade.user_id == trade.user_id)
    if trade.setup_id:
        query = query.filter(Trade.setup_id == trade.setup_id)
    if trade.session:
        query = query.filter(Trade.session == trade.session)
    if trade.direction:
        query = query.filter(Trade.direction == trade.direction)

    samples = query.all()

    # Compute R multiples for closed trades
    closed = [t for t in samples if t.r_multiple is not None]
    sample_size = len(closed)
    wins = len([t for t in closed if t.result == 'Win'])
    win_rate = round((wins / sample_size) * 100, 2) if sample_size > 0 else None
    avg_r = round(sum([t.r_multiple for t in closed]) / sample_size, 2) if sample_size > 0 else None

    if sample_size < 20:
        confidence = 'Low'
    elif sample_size <= 50:
        confidence = 'Medium'
    else:
        confidence = 'High'
        

    return {
        'sample_size': sample_size,
        'win_rate': win_rate,
        'avg_r': avg_r,
        'confidence': confidence,
    }


def narrative(trade, compliance_score, issues, stats):
    parts = []
    parts.append(f'Compliance score: {compliance_score}%')
    if issues:
        parts.append('Issues: ' + '; '.join(issues))

    if stats.get('sample_size'):
        parts.append(f"Historical win rate: {stats['win_rate']}% (n={stats['sample_size']}, confidence={stats['confidence']})")
    else:
        parts.append('No historical matches to compute stats')

    # Give neutral advisory tips
    advice = []
    if 'Risk percentage must be positive' in issues:
        advice.append('Use a positive risk percentage')
    if any('R:R' in i for i in issues):
        advice.append('Aim for R:R > 1 to ensure reward justifies risk')
    advice.append('Keep lessons short and focused; record whether you follow the plan')

    parts.append('Advice: ' + ' '.join(advice))

    return ' '.join(parts)


def evaluate_trade(trade):
    score, issues = compliance_checks(trade)
    stats = historical_stats(trade, None)
    text = narrative(trade, score, issues, stats)

    # Risk rating simple heuristic
    risk_rating = 'Low'
    if trade.risk_pct > 4 or score < 50:
        risk_rating = 'High'
    elif trade.risk_pct > 2 or score < 75:
        risk_rating = 'Moderate'

    return {
        'compliance': score,
        'issues': issues,
        'historical': stats,
        'risk_rating': risk_rating,
        'insight': text,
    }

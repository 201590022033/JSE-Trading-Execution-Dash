"""Use the dashboard's existing pure calculator with its displayed assumptions."""
from decimal import Decimal, InvalidOperation
from application.strategy_radar.trade_plan import build_trade_plan


def calculate(proposal):
    if proposal.get('state') != 'CONDITIONAL_REFERENCE':
        return None
    try:
        entry, stop, target = (proposal[k] for k in ('entry_reference', 'stop_reference', 'target_reference'))
        fields = {'product': 'CASH_SHARE', 'direction': 'LONG', 'price_unit': 'ZAR',
                  'entry': format(entry, '.2f'), 'stop_trigger': format(stop, '.2f'),
                  'target': format(target, '.2f'), 'risk_budget': '5000', 'notional_cap': '100000',
                  'holding_horizon': '3 trading sessions', 'trailing_mode': 'NONE', 'spread_bps': '20',
                  'brokerage_rate': '0.005', 'stop_limit': '', 'trailing_distance': ''}
        sizing = build_trade_plan(fields)
        quantity = sizing.get('size_suggestion', {}).get('quantity')
        if not quantity:
            return None
        fields['quantity'] = quantity
        plan = build_trade_plan(fields)
        stop_result, target_result = plan.get('stop_estimate') or {}, plan.get('target_estimate') or {}
        loss = Decimal(str(stop_result['estimated_loss']))
        net = Decimal(str(target_result.get('net_profit', target_result.get('net_pnl'))))
        costs = Decimal(str(target_result.get('estimated_costs_including_spread', target_result.get('total_costs'))))
        entry_value, stop_value, qty = Decimal(fields['entry']), Decimal(fields['stop_trigger']), Decimal(quantity)
        distance = entry_value - stop_value
        if not all(n.is_finite() for n in (loss, net, costs, entry_value, stop_value, qty)) or loss <= 0 or distance <= 0 or qty <= 0:
            return None
        return {'entry': fields['entry'], 'stop': fields['stop_trigger'], 'target': fields['target'],
                'quantity': quantity, 'loss_at_stop': str(loss), 'net_at_target': str(net),
                'net_reward_risk': str((net / loss).quantize(Decimal('.01'))),
                'costs_pct_stop_distance': str((costs / (qty * distance) * 100).quantize(Decimal('.01'))),
                'derivation': 'Net R:R is target net divided by stop loss. Cost percent is target round-trip costs divided by quantity times entry-to-stop distance.',
                'assumptions': 'R5000 price-risk budget, R100000 cap, 0.5% brokerage and 20 bps spread; account costs unverified.'}
    except (ValueError, KeyError, TypeError, ArithmeticError, InvalidOperation):
        return None

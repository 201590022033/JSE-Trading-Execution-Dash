"""Per-contract Project B cost estimates that never hide missing charges."""
from dataclasses import dataclass
import math

VERSION = 'project-b-costs-v2'
PROVISIONAL_OST_BROKER_FEE_PER_CONTRACT = 12.50
PROVISIONAL_OST_VAT_RATE = 0.15


@dataclass(frozen=True)
class FuturesCostSchedule:
    schedule_id: str
    instrument_id: str
    currency: str
    broker_fee_per_contract: float | None
    broker_vat_rate: float | None
    exchange_fee_bps: float | None
    spread_bps: float | None
    slippage_ticks: float | None
    contract_multiplier: float | None
    tick_size: float | None
    verified: bool = False
    assumptions: tuple[str, ...] = ()
    version: str = VERSION
    exchange_fee_per_contract: float | None = None
    clearing_fee_per_contract: float | None = None
    other_levy_per_contract: float | None = None
    source_name: str | None = None
    source_url: str | None = None
    checked_at: str | None = None
    effective_at: str | None = None

    def __post_init__(self):
        if not self.schedule_id or not self.instrument_id:
            raise ValueError('Cost schedule and instrument identity required')
        if len(self.currency) != 3 or not self.currency.isalpha() or not self.currency.isupper():
            raise ValueError('Currency must be an uppercase three-letter code')
        for name in (
            'broker_fee_per_contract', 'exchange_fee_bps', 'spread_bps',
            'slippage_ticks', 'exchange_fee_per_contract',
            'clearing_fee_per_contract', 'other_levy_per_contract',
        ):
            value = getattr(self, name)
            if value is not None and (isinstance(value, bool) or not math.isfinite(value) or value < 0):
                raise ValueError(f'{name} must be finite and nonnegative or unknown')
        if self.broker_vat_rate is not None and (
            isinstance(self.broker_vat_rate, bool) or not math.isfinite(self.broker_vat_rate) or
            not 0 <= self.broker_vat_rate <= 1
        ):
            raise ValueError('broker_vat_rate must be a fraction from zero to one or unknown')
        for name in ('contract_multiplier', 'tick_size'):
            value = getattr(self, name)
            if value is not None and (isinstance(value, bool) or not math.isfinite(value) or value <= 0):
                raise ValueError(f'{name} must be positive and finite or unknown')
        if not self.verified and not self.assumptions:
            raise ValueError('Provisional costs require explicit assumptions')
        if not isinstance(self.assumptions, tuple):
            raise ValueError('Assumptions must be immutable')
        if self.verified and any(getattr(self, name) is None for name in (
            'broker_fee_per_contract', 'broker_vat_rate',
            'clearing_fee_per_contract',
            'other_levy_per_contract', 'spread_bps', 'slippage_ticks',
            'contract_multiplier', 'tick_size',
        )):
            raise ValueError('Verified schedules require every cost and contract component')
        if self.verified and self.exchange_fee_bps is None and self.exchange_fee_per_contract is None:
            raise ValueError('Verified schedules require an explicit exchange-fee basis')


@dataclass(frozen=True)
class FuturesCostEstimate:
    status: str
    total: float | None
    known_subtotal: float
    currency: str
    contract_turnover: float
    components: dict
    missing_components: tuple[str, ...]
    schedule_id: str
    assumptions: tuple[str, ...]
    version: str = VERSION


def provisional_ost_schedule(instrument_id):
    return FuturesCostSchedule(
        schedule_id='OST_PUBLIC_FUTURES_BROKERAGE_PROVISIONAL_2026-11-30',
        instrument_id=instrument_id,
        currency='ZAR',
        broker_fee_per_contract=PROVISIONAL_OST_BROKER_FEE_PER_CONTRACT,
        broker_vat_rate=None,
        exchange_fee_bps=None,
        spread_bps=None,
        slippage_ticks=None,
        contract_multiplier=None,
        tick_size=None,
        verified=False,
        assumptions=(
            'R12.50 per contract ex VAT is the provisional public OST brokerage input.',
            'Account applicability, VAT, exchange pass-through, spread, slippage, multiplier and tick are unverified.',
        ),
    )


def public_ost_reference_schedule(instrument_id):
    normalized_id = str(instrument_id).upper()
    family = 'ALMI' if normalized_id.startswith(('ALMI', 'ALSIMN')) else (
        'ALSI' if normalized_id.startswith('ALSI') else None
    )
    multiplier = {'ALSI': 10.0, 'ALMI': 1.0}.get(family)
    return FuturesCostSchedule(
        schedule_id='OST_PUBLIC_FUTURES_COST_REFERENCE_2026-12-08',
        instrument_id=instrument_id,
        currency='ZAR',
        broker_fee_per_contract=PROVISIONAL_OST_BROKER_FEE_PER_CONTRACT,
        broker_vat_rate=PROVISIONAL_OST_VAT_RATE,
        exchange_fee_bps=None,
        spread_bps=None,
        slippage_ticks=None,
        contract_multiplier=multiplier,
        tick_size=None,
        verified=False,
        assumptions=(
            'Public OST brokerage is R12.50 per contract per side excluding VAT; account applicability is unverified.',
            '15% standard VAT is applied to the public brokerage reference only; all-in fees are incomplete.',
            'The public OST ALSI/ALMI point value is a reference only and is not verified for this account.',
            'Exchange, clearing, other levies, spread, slippage and tick size remain unknown.',
        ),
        exchange_fee_per_contract=None,
        clearing_fee_per_contract=None,
        other_levy_per_contract=None,
        source_name='Standard Bank OST public futures and fees pages; SARS standard VAT rate',
        source_url='https://onlinesharetrading.standardbank.co.za/standimg/OST/fees-and-costs.html',
        checked_at='2026-12-08',
    )


def transition_cost(schedule, previous_contracts, target_contracts, price):
    values = (previous_contracts, target_contracts, price)
    if any(isinstance(x, bool) or not math.isfinite(x) for x in values) or price <= 0:
        raise ValueError('Positions and price must be finite; price must be positive')
    if any(x != round(x) for x in values[:2]):
        raise ValueError('Index futures positions must use whole contracts')
    turnover = abs(target_contracts - previous_contracts)
    if turnover == 0:
        components = {'brokerage_ex_vat': 0.0, 'broker_vat': 0.0,
                      'exchange': 0.0, 'clearing': 0.0, 'other_levies': 0.0,
                      'spread': 0.0, 'slippage': 0.0}
        status = 'VERIFIED' if schedule.verified else 'PROVISIONAL'
        return FuturesCostEstimate(status, 0.0, 0.0, schedule.currency, 0.0,
                                   components, (), schedule.schedule_id,
                                   schedule.assumptions)
    notional = None if schedule.contract_multiplier is None else turnover * price * schedule.contract_multiplier
    components = {
        'brokerage_ex_vat': None,
        'broker_vat': None,
        'exchange': None,
        'clearing': None,
        'other_levies': None,
        'spread': None,
        'slippage': None,
    }
    missing = []
    if schedule.broker_fee_per_contract is None:
        missing.append('broker_fee_per_contract')
    else:
        components['brokerage_ex_vat'] = turnover * schedule.broker_fee_per_contract
        if schedule.broker_vat_rate is None:
            missing.append('broker_vat_rate')
        else:
            components['broker_vat'] = components['brokerage_ex_vat'] * schedule.broker_vat_rate
    if schedule.exchange_fee_bps is None:
        if schedule.exchange_fee_per_contract is None:
            missing.append('exchange_fee')
        else:
            components['exchange'] = turnover * schedule.exchange_fee_per_contract
    elif notional is None:
        missing.append('contract_multiplier')
    else:
        components['exchange'] = notional * schedule.exchange_fee_bps / 10000
    for component, field_name in (
        ('clearing', 'clearing_fee_per_contract'),
        ('other_levies', 'other_levy_per_contract'),
    ):
        fee = getattr(schedule, field_name)
        if fee is None:
            missing.append(field_name)
        else:
            components[component] = turnover * fee
    if schedule.spread_bps is None:
        missing.append('spread_bps')
    elif notional is None:
        missing.append('contract_multiplier')
    else:
        components['spread'] = notional * schedule.spread_bps / 20000
    if schedule.slippage_ticks is None:
        missing.append('slippage_ticks')
    elif schedule.tick_size is None:
        missing.append('tick_size')
    elif schedule.contract_multiplier is None:
        missing.append('contract_multiplier')
    else:
        components['slippage'] = (turnover * math.ceil(schedule.slippage_ticks) *
                                  schedule.tick_size * schedule.contract_multiplier)
    missing = tuple(dict.fromkeys(missing))
    known = sum(value for value in components.values() if value is not None)
    total = known if not missing else None
    status = 'VERIFIED' if not missing and schedule.verified else 'PROVISIONAL' if not missing else 'PARTIAL'
    return FuturesCostEstimate(status, total, known, schedule.currency, turnover,
                               components, missing, schedule.schedule_id,
                               schedule.assumptions)

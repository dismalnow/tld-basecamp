"""US volume and weight for the save listings."""

from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal, localcontext

LITERS_PER_US_GALLON = Decimal("3.785411784")
KG_PER_POUND = Decimal("0.45359237")
_HUNDREDTH = Decimal("0.01")


def metric_amount(amount: Decimal, scale: int = 1) -> Decimal:
    """Scale, then round half up to two decimals, the way the game shows an amount on its screen."""
    with localcontext() as context:
        # Keep every stored digit and at least the third decimal that decides the rounding.
        context.prec = max(len(amount.as_tuple().digits), amount.adjusted() + 4)
        context.rounding = ROUND_DOWN
        return (amount / scale).quantize(_HUNDREDTH, rounding=ROUND_HALF_UP)


def us_amount(amount: Decimal, metric_per_unit: Decimal, scale: int = 1) -> Decimal:
    """Convert rounded metric units and cut at two decimals, as the game shows them on its screen."""
    metric = metric_amount(amount, scale)
    with localcontext() as context:
        context.prec = max(len(metric.as_tuple().digits), metric.adjusted() - metric_per_unit.adjusted() + 4)
        context.rounding = ROUND_DOWN
        return (metric / metric_per_unit).quantize(_HUNDREDTH)

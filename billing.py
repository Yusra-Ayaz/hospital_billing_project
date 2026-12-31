from data import CLINIC_CONFIG

MAX_AMOUNT = 1000000000


def _cents(value):
    """Return a valid dollar amount in integer cents, or None."""
    if type(value) not in (int, float) or type(value) is bool or value != value or value < 0 or value > MAX_AMOUNT:
        return None
    try:
        return int(round(float(value) * 100 + 1e-9))
    except (OverflowError, ValueError):
        return None


def _dollars(cents):
    """Return integer cents as a dollar float."""
    return cents / 100.0


def _percent(cents, rate):
    """Apply a percentage and round half up to cents."""
    return int((cents * rate * 2 + 100) // 200) if rate >= 0 else 0


def _rate(value):
    """Return a valid percentage, or None."""
    if type(value) not in (int, float) or type(value) is bool or value != value or not 0 <= value <= 100:
        return None
    return float(value)


def calculate_total(*charges):
    """Add valid amounts, returning None if any amount is invalid."""
    amounts = [_cents(charge) for charge in charges]
    if any(amount is None for amount in amounts):
        return None
    return _dollars(sum(amounts))


def calculate_test_charges(tests, test_prices):
    """Add recognized test prices safely."""
    if type(tests) is not list or type(test_prices) is not dict:
        return None
    prices = []
    for test in tests:
        if not isinstance(test, str) or test not in test_prices:
            return None
        price = _cents(test_prices[test])
        if price is None:
            return None
        prices.append(price)
    return _dollars(sum(prices))


def calculate_insurance_coverage(consultation_fee, test_charges, config):
    """Return insurance coverage by charge type, or None for invalid data."""
    consultation, tests = _cents(consultation_fee), _cents(test_charges)
    settings = config if type(config) is dict else None
    if consultation is None or tests is None or settings is None:
        return None
    rates = [_rate(settings.get("consultation_cover")), _rate(settings.get("test_cover"))]
    if any(rate is None for rate in rates):
        return None
    consult_covered = _percent(consultation, rates[0])
    tests_covered = _percent(tests, rates[1])
    return {"consultation": _dollars(consult_covered), "tests": _dollars(tests_covered), "total": _dollars(consult_covered + tests_covered)}


def calculate_bill(consultation_fee, test_charges=0.0, config=CLINIC_CONFIG, **options):
    """Calculate a bill using dollar amounts and safe validation."""
    consultation, tests = _cents(consultation_fee), _cents(test_charges)
    if consultation is None or tests is None or type(config) is not dict:
        return None
    for key in ("insurance", "senior_discount", "include_tests"):
        if key in options and type(options[key]) is not bool:
            return None
    include_tests = options.get("include_tests", True)
    if not include_tests:
        tests = 0
    insurance = options.get("insurance", False)
    senior = options.get("senior_discount", False)
    coverage = calculate_insurance_coverage(_dollars(consultation), _dollars(tests), config) if insurance else {"consultation": 0.0, "tests": 0.0, "total": 0.0}
    discount_rate, tax_rate = _rate(config.get("senior_discount")), _rate(config.get("tax_rate"))
    if coverage is None or discount_rate is None or tax_rate is None:
        return None
    covered_consult, covered_tests = _cents(coverage["consultation"]), _cents(coverage["tests"])
    covered_total = covered_consult + covered_tests
    subtotal = consultation + tests
    after_insurance = max(0, subtotal - covered_total)
    discount = _percent(after_insurance, discount_rate) if senior else 0
    taxable = max(0, after_insurance - discount)
    tax = _percent(taxable, tax_rate)
    return {"consultation_fee": _dollars(consultation), "test_charges": _dollars(tests), "subtotal": _dollars(subtotal),
            "insurance_coverage": coverage, "senior_discount": _dollars(discount),
            "taxable_amount": _dollars(taxable), "tax": _dollars(tax), "total": _dollars(taxable + tax),
            "currency": config.get("currency") if isinstance(config.get("currency"), str) and config.get("currency") else CLINIC_CONFIG["currency"]}

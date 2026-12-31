from billing import _cents, _dollars, calculate_bill, calculate_test_charges
from data import CLINIC_CONFIG, appointments as DEFAULT_APPOINTMENTS, doctors as DEFAULT_DOCTORS, patients as DEFAULT_PATIENTS, test_prices as DEFAULT_TEST_PRICES
from validators import validate_appointment


def _sort_key(value):
    """Order mixed IDs consistently."""
    return (type(value).__name__, str(value))


def _records(rows, patients, doctors, prices):
    """Return valid rows with unique string IDs."""
    if type(rows) is not list or type(patients) is not dict or type(doctors) is not dict or type(prices) is not dict:
        return []
    result, seen = [], set()
    for row in rows:
        try:
            valid, _ = validate_appointment(row, patients, doctors, prices, False)
            if valid and row["appointment_id"] not in seen:
                seen.add(row["appointment_id"])
                result.append(row)
        except (KeyError, TypeError, ValueError):
            pass
    return result


def _bill(row, patients, doctors, prices, config):
    """Return a completed visit bill or None."""
    patient, doctor = patients[row["patient_id"]], doctors[row["doctor_id"]]
    charges = calculate_test_charges(row["tests"], prices)
    settings = config if type(config) is dict else {}
    senior_age = settings.get("senior_age", CLINIC_CONFIG["senior_age"])
    senior = type(senior_age) is int and patient["age"] >= senior_age
    return calculate_bill(doctor["fee"], charges, settings, insurance=patient["insurance"], senior_discount=senior)


def _top(values):
    """Return sorted IDs tied at positive maximum."""
    if not values or max(values.values(), default=0) <= 0:
        return []
    maximum = max(values.values())
    return sorted([key for key, value in values.items() if value == maximum], key=_sort_key)


def generate_doctor_report(appointments=DEFAULT_APPOINTMENTS, doctors=DEFAULT_DOCTORS, patients=DEFAULT_PATIENTS, test_prices=DEFAULT_TEST_PRICES, config=CLINIC_CONFIG):
    """Build doctor counts and gross revenue totals."""
    doctors = doctors if type(doctors) is dict else {}
    patients = patients if type(patients) is dict else {}
    test_prices = test_prices if type(test_prices) is dict else {}
    records = _records(appointments, patients, doctors, test_prices)
    report = {key: {"appointments": 0, "completed": 0, "cancelled": 0, "revenue": 0.0, "average_bill": 0.0} for key in doctors}
    revenue_cents = {key: 0 for key in doctors}
    for row in records:
        entry = report[row["doctor_id"]]
        entry["appointments"] += 1
        entry["cancelled"] += row["status"] == "cancelled"
        if row["status"] == "completed":
            entry["completed"] += 1
            bill = _bill(row, patients, doctors, test_prices, config)
            if bill is not None:
                revenue = _cents(bill["total"]) + _cents(bill["insurance_coverage"]["total"])
                revenue_cents[row["doctor_id"]] += revenue
    for doctor_id, entry in report.items():
        entry["revenue"] = _dollars(revenue_cents[doctor_id])
        if entry["completed"]:
            total_cents = revenue_cents[doctor_id]
            entry["average_bill"] = _dollars((total_cents * 2 + entry["completed"]) // (2 * entry["completed"]))
    specialization_counts = {}
    for doctor_id, doctor in doctors.items():
        if type(doctor) is dict and isinstance(doctor.get("specialization"), str):
            specialization_counts[doctor["specialization"]] = specialization_counts.get(doctor["specialization"], 0) + report[doctor_id]["appointments"]
    sorted_by_revenue = sorted(report, key=lambda doctor_id: (-report[doctor_id]["revenue"], _sort_key(doctor_id)))
    return {"doctors": report, "most_requested_doctor": _top({key: value["appointments"] for key, value in report.items()}),
            "most_requested_specialization": _top(specialization_counts), "doctors_by_revenue": sorted_by_revenue}


def generate_patient_report(appointments=DEFAULT_APPOINTMENTS, patients=DEFAULT_PATIENTS, doctors=DEFAULT_DOCTORS, test_prices=DEFAULT_TEST_PRICES, config=CLINIC_CONFIG):
    """Build patient appointment and spending summaries."""
    patients = patients if type(patients) is dict else {}
    doctors = doctors if type(doctors) is dict else {}
    test_prices = test_prices if type(test_prices) is dict else {}
    settings = config if type(config) is dict else {}
    records = _records(appointments, patients, doctors, test_prices)
    report = {key: {"appointments": 0, "completed": 0, "cancelled": 0, "total_charges": 0.0, "insurance_coverage": 0.0, "patient_paid": 0.0} for key in patients}
    totals_cents = {key: {"total_charges": 0, "insurance_coverage": 0, "patient_paid": 0} for key in patients}
    for row in records:
        entry = report[row["patient_id"]]
        entry["appointments"] += 1
        if row["status"] == "cancelled":
            entry["cancelled"] += 1
        elif row["status"] == "completed":
            entry["completed"] += 1
            bill = _bill(row, patients, doctors, test_prices, settings)
            if bill is not None:
                totals = totals_cents[row["patient_id"]]
                totals["total_charges"] += _cents(bill["subtotal"])
                totals["insurance_coverage"] += _cents(bill["insurance_coverage"]["total"])
                totals["patient_paid"] += _cents(bill["total"])
    for patient_id, totals in totals_cents.items():
        for field, cents in totals.items():
            report[patient_id][field] = _dollars(cents)
    max_count = max((item["appointments"] for item in report.values()), default=0)
    age = settings.get("senior_age", CLINIC_CONFIG["senior_age"])
    return {"patients": report, "highest_spender": _top({key: value["patient_paid"] for key, value in report.items()}),
            "most_appointments": sorted([key for key, value in report.items() if value["appointments"] == max_count], key=_sort_key) if max_count else [],
            "no_completed_appointment": [key for key, value in report.items() if value["completed"] == 0],
            "insured_patients": [key for key, value in patients.items() if type(value) is dict and value.get("insurance") is True],
            "senior_patients": [key for key, value in patients.items() if type(age) is int and type(value) is dict and type(value.get("age")) is int and value["age"] >= age],
            "patients_by_spending": sorted(report, key=lambda patient_id: (-report[patient_id]["patient_paid"], _sort_key(patient_id)))}


def generate_clinic_report(appointments=DEFAULT_APPOINTMENTS, patients=DEFAULT_PATIENTS, doctors=DEFAULT_DOCTORS, test_prices=DEFAULT_TEST_PRICES, config=CLINIC_CONFIG):
    """Build clinic totals from valid appointment records."""
    patients = patients if type(patients) is dict else {}
    doctors = doctors if type(doctors) is dict else {}
    prices = test_prices if type(test_prices) is dict else {}
    records = _records(appointments, patients, doctors, prices)
    completed = [row for row in records if row["status"] == "completed"]
    bills = [bill for bill in (_bill(row, patients, doctors, prices, config) for row in completed) if bill is not None]
    doc_report = generate_doctor_report(records, doctors, patients, prices, config)
    patient_report = generate_patient_report(records, patients, doctors, prices, config)
    settings = config if type(config) is dict else {}
    return {"total_patients": len(patients), "total_doctors": len(doctors), "total_appointments": len(records),
            "completed": sum(row["status"] == "completed" for row in records), "cancelled": sum(row["status"] == "cancelled" for row in records),
            "pending": sum(row["status"] == "pending" for row in records),
            "consultation_revenue": _dollars(sum(_cents(bill["consultation_fee"]) for bill in bills)),
            "test_revenue": _dollars(sum(_cents(bill["test_charges"]) for bill in bills)),
            "insurance_coverage": _dollars(sum(_cents(bill["insurance_coverage"]["total"]) for bill in bills)),
            "patient_revenue": _dollars(sum(_cents(bill["total"]) for bill in bills)),
            "most_requested_specialization": doc_report["most_requested_specialization"],
            "highest_spending_patient": patient_report["highest_spender"],
            "currency": settings.get("currency") if isinstance(settings.get("currency"), str) and settings.get("currency") else CLINIC_CONFIG["currency"]}

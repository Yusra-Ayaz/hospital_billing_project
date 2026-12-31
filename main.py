from appointments import cancel_appointment, process_appointment
from data import CLINIC_CONFIG, appointments, doctors, patients, test_prices
from reports import generate_clinic_report, generate_doctor_report, generate_patient_report


def _display(items):
    return ", ".join(items) if items else "None"


def _named_items(items, records):
    """Format known record IDs with names."""
    return [
        str(records[item].get("name", item)) + " (" + item + ")"
        for item in items
        if type(records.get(item)) is dict
    ]


def main(appointment_data=None, patient_data=None, doctor_data=None, price_data=None, config=None):
    """Print appointment results and safe reports."""
    rows = appointments if appointment_data is None else appointment_data
    patient_rows = patients if patient_data is None else patient_data
    doctor_rows = doctors if doctor_data is None else doctor_data
    prices = test_prices if price_data is None else price_data
    settings = CLINIC_CONFIG if config is None else config
    currency_value = settings.get("currency") if type(settings) is dict else None
    currency = currency_value if isinstance(currency_value, str) and currency_value else CLINIC_CONFIG["currency"]
    print("Processing appointments")
    processed = None
    rows = rows if type(rows) is list else []
    for row in rows:
        appointment_id = row.get("appointment_id") if type(row) is dict else "UNKNOWN"
        message, processed = process_appointment(
            appointment_id, rows, patient_rows, doctor_rows, prices, settings, processed
        )
        print(message)
    demo_rows = [
        dict(row, tests=row["tests"][:]) if type(row) is dict and type(row.get("tests")) is list else dict(row) if type(row) is dict else row
        for row in rows
    ]
    demo_rows.append({"appointment_id": "A005", "patient_id": "P999", "doctor_id": "D001", "status": "completed", "tests": []})
    demo_rows.append({"appointment_id": "A006", "patient_id": "P001", "doctor_id": "D001", "status": "pending", "tests": []})
    message, _ = process_appointment(
        "A005", demo_rows, patient_rows, doctor_rows, prices, settings, processed
    )
    print(message)
    message, demo_rows = cancel_appointment(
        "A006", demo_rows, patient_rows, doctor_rows, prices
    )
    print(message)
    doctors_report = generate_doctor_report(
        rows, doctor_rows, patient_rows, prices, settings
    )
    patients_report = generate_patient_report(
        rows, patient_rows, doctor_rows, prices, settings
    )
    print("Doctor report")
    for doctor_id, info in doctors_report["doctors"].items():
        doctor = doctor_rows.get(doctor_id) if type(doctor_rows) is dict else None
        name = doctor.get("name", doctor_id) if type(doctor) is dict else doctor_id
        print(
            f"{name} ({doctor_id}): appointments {info['appointments']}, "
            f"completed {info['completed']}, cancelled {info['cancelled']}, "
            f"revenue {currency}{info['revenue']:.2f}, average {currency}{info['average_bill']:.2f}"
        )
    print(
        "Most requested doctor: "
        f"{_display(_named_items(doctors_report['most_requested_doctor'], doctor_rows))}"
    )
    print(f"Most requested specialization: {_display(doctors_report['most_requested_specialization'])}")
    print(
        "Doctors by revenue: "
        f"{_display(_named_items(doctors_report['doctors_by_revenue'], doctor_rows))}"
    )
    print("Patient report")
    for patient_id, info in patients_report["patients"].items():
        patient = patient_rows.get(patient_id) if type(patient_rows) is dict else None
        name = patient.get("name", patient_id) if type(patient) is dict else patient_id
        print(
            f"{name} ({patient_id}): appointments {info['appointments']}, "
            f"completed {info['completed']}, cancelled {info['cancelled']}, "
            f"charges {currency}{info['total_charges']:.2f}, "
            f"insurance {currency}{info['insurance_coverage']:.2f}, "
            f"paid {currency}{info['patient_paid']:.2f}"
        )
    print(
        "Patients by spending: "
        f"{_display(_named_items(patients_report['patients_by_spending'], patient_rows))}"
    )
    print(
        "Highest spender: "
        f"{_display(_named_items(patients_report['highest_spender'], patient_rows))}"
    )
    print(
        "Most appointments: "
        f"{_display(_named_items(patients_report['most_appointments'], patient_rows))}"
    )
    print(
        "No completed appointment: "
        f"{_display(_named_items(patients_report['no_completed_appointment'], patient_rows))}"
    )
    print(
        f"Insured: {_display(_named_items(patients_report['insured_patients'], patient_rows))}"
    )
    print(
        f"Seniors: {_display(_named_items(patients_report['senior_patients'], patient_rows))}"
    )
    report = generate_clinic_report(
        rows, patient_rows, doctor_rows, prices, settings
    )
    labels = (
        ("Total Patients", "total_patients"),
        ("Total Doctors", "total_doctors"),
        ("Total Appointments", "total_appointments"),
        ("Completed", "completed"),
        ("Cancelled", "cancelled"),
        ("Pending", "pending"),
    )
    dashboard = [f"{label}: {report[key]}" for label, key in labels]
    dashboard.extend(
        (
            f"Total Consultation Revenue: {report['currency']}{report['consultation_revenue']:.2f}",
            f"Total Test Revenue: {report['currency']}{report['test_revenue']:.2f}",
            f"Total Insurance Coverage: {report['currency']}{report['insurance_coverage']:.2f}",
            f"Total Patient Revenue: {report['currency']}{report['patient_revenue']:.2f}",
            "Most Requested Specialization: "
            f"{_display(report['most_requested_specialization'])}",
        )
    )
    highest = _named_items(report["highest_spending_patient"], patient_rows)
    dashboard.append(f"Highest Spending Patient: {_display(highest)}")
    border = "=" * max(len("CLINIC DASHBOARD"), *(len(line) for line in dashboard))
    print(border)
    print("CLINIC DASHBOARD")
    print(border)
    for line in dashboard:
        print(line)
    print(border)
    return report


if __name__ == "__main__":
    main()

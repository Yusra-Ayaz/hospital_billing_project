from copy import deepcopy
from contextlib import redirect_stdout
from io import StringIO
import sys
from appointments import cancel_appointment, process_appointment
from billing import calculate_bill, calculate_test_charges, calculate_total
from data import CLINIC_CONFIG, appointments, doctors, patients, test_prices
from main import main
from reports import _top, generate_clinic_report, generate_doctor_report, generate_patient_report
from validators import validate_appointment


def sample(**changes):
    row = {"appointment_id": "T1", "patient_id": "P001", "doctor_id": "D001", "status": "completed", "tests": []}
    row.update(changes)
    return row


def test_data_dollars_and_dicts():
    assert doctors["D001"]["fee"] == 5000 and test_prices["MRI"] == 8000
    assert all(type(row) is dict for row in appointments)


def test_process_unknown_id():
    assert "does not exist" in process_appointment("missing", appointments, patients, doctors, test_prices)[0]


def test_process_unavailable_doctor():
    local = deepcopy(doctors); local["D001"]["available"] = False
    assert "not available" in process_appointment("T1", [sample()], patients, local, test_prices)[0]


def test_non_boolean_flags():
    local_patients = deepcopy(patients); local_patients["P001"]["insurance"] = 1
    local_doctors = deepcopy(doctors); local_doctors["D001"]["available"] = 1
    assert not validate_appointment(sample(), local_patients, doctors, test_prices)[0]
    assert not validate_appointment(sample(), patients, local_doctors, test_prices)[0]


def test_bad_price_and_non_list_tests():
    prices = dict(test_prices); prices["ECG"] = "bad"
    assert calculate_test_charges(["ECG"], prices) is None
    assert calculate_test_charges("ECG", test_prices) is None
    assert not validate_appointment(sample(tests="ECG"), patients, doctors, test_prices)[0]


def test_invalid_amount_rate_tax():
    assert calculate_total(2, "bad") is None
    assert calculate_bill("bad") is None
    assert calculate_bill(100, 0, {"tax_rate": "bad", "senior_discount": 0, "consultation_cover": 0, "test_cover": 0}) is None
    assert calculate_bill(100, 0, {"tax_rate": 101, "senior_discount": 0, "consultation_cover": 0, "test_cover": 0}) is None


def test_cancel_returns_new_list():
    original = [sample(status="pending")]
    msg, changed = cancel_appointment("T1", original, patients, doctors, test_prices)
    assert "CANCELLED" in msg and changed[0]["status"] == "cancelled" and original[0]["status"] == "pending"


def test_duplicate_ids_reports_and_past_visits():
    rows = [sample(), sample()]
    report = generate_patient_report(rows, patients, doctors, test_prices)
    assert report["patients"]["P001"]["completed"] == 1


def test_senior_insured_and_no_completed_lists():
    report = generate_patient_report([], patients, doctors, test_prices)
    assert "P004" in report["senior_patients"]
    assert set(report["insured_patients"]) == {"P001", "P003"}
    assert set(report["no_completed_appointment"]) == set(patients)


def test_bad_records_do_not_crash_main():
    assert main(appointment_data=[None, {"appointment_id": [], "status": {}}, sample(patient_id=[])]) == generate_clinic_report([None, {"appointment_id": [], "status": {}}, sample(patient_id=[])])


def test_reports_use_dollar_values_and_sort_keys():
    doc = generate_doctor_report(appointments, doctors, patients, test_prices)
    pat = generate_patient_report(appointments, patients, doctors, test_prices)
    assert doc["doctors"]["D001"]["revenue"] == 13350.0
    assert doc["doctors_by_revenue"][0] == "D001"
    assert pat["patients_by_spending"][0] == "P004"
    assert generate_clinic_report()["consultation_revenue"] == 12000.0


def test_invalid_patient_id_exact():
    assert validate_appointment(sample(patient_id="PX"), patients, doctors, test_prices) == (False, "Patient PX does not exist")


def test_invalid_doctor_id_exact():
    assert validate_appointment(sample(doctor_id="DX"), patients, doctors, test_prices) == (False, "Doctor DX does not exist")


def test_invalid_appointment_id_exact():
    assert validate_appointment(sample(appointment_id=""), patients, doctors, test_prices) == (False, "appointment ID is missing or invalid")


def test_invalid_test_exact():
    assert validate_appointment(sample(tests=["No Test"]), patients, doctors, test_prices) == (False, "appointment contains an invalid test")


def test_duplicate_test_exact():
    assert validate_appointment(sample(tests=["ECG", "ECG"]), patients, doctors, test_prices) == (False, "appointment contains duplicate tests")


def test_empty_tests_exact():
    assert validate_appointment(sample(tests=[]), patients, doctors, test_prices) == (True, "valid appointment")


def test_non_list_tests_exact():
    assert validate_appointment(sample(tests=("ECG",)), patients, doctors, test_prices) == (False, "tests must be a list")


def test_bad_test_price_exact():
    prices = dict(test_prices); prices["ECG"] = True
    assert calculate_test_charges(["ECG"], prices) is None


def test_negative_age_exact():
    local = deepcopy(patients); local["P001"]["age"] = -1
    assert validate_appointment(sample(), local, doctors, test_prices) == (False, "patient age must be an integer from 0 to 120")


def test_text_age_exact():
    local = deepcopy(patients); local["P001"]["age"] = "sixty"
    assert validate_appointment(sample(), local, doctors, test_prices) == (False, "patient age must be an integer from 0 to 120")


def test_boolean_age_exact():
    local = deepcopy(patients); local["P001"]["age"] = True
    assert validate_appointment(sample(), local, doctors, test_prices) == (False, "patient age must be an integer from 0 to 120")


def test_boolean_fee_exact():
    local = deepcopy(doctors); local["D001"]["fee"] = True
    assert validate_appointment(sample(), patients, local, test_prices) == (False, "doctor fee must be a non-negative amount")


def test_boolean_amount_exact():
    assert calculate_total(12.0, True) is None


def test_non_boolean_insurance_exact():
    local = deepcopy(patients); local["P001"]["insurance"] = 1
    assert validate_appointment(sample(), local, doctors, test_prices) == (False, "patient insurance must be boolean")


def test_non_boolean_availability_exact():
    local = deepcopy(doctors); local["D001"]["available"] = 1
    assert validate_appointment(sample(), patients, local, test_prices) == (False, "doctor availability must be boolean")


def test_bad_rate_exact():
    config = {"consultation_cover": True, "test_cover": 0.0, "senior_discount": 0.0, "tax_rate": 0.0}
    assert calculate_bill(100.0, 0.0, config, insurance=True) is None


def test_tax_exact():
    config = {"consultation_cover": 0.0, "test_cover": 0.0, "senior_discount": 0.0, "tax_rate": 10.0}
    assert calculate_bill(100.0, 0.0, config)["total"] == 110.0


def test_invalid_status_exact():
    assert validate_appointment(sample(status="unknown"), patients, doctors, test_prices) == (False, "status must be completed, cancelled, or pending")


def test_cancel_completed_exact():
    message, changed = cancel_appointment("T1", [sample()], patients, doctors, test_prices)
    assert message == "T1 -> REJECTED | Reason: Only pending appointments can be cancelled (current status: completed)"
    assert changed == [sample()]


def test_cancel_pending_exact():
    row = sample(status="pending")
    assert cancel_appointment("T1", [row], patients, doctors, test_prices) == ("T1 -> CANCELLED | Reason: Appointment cancelled", [sample(status="cancelled")])


def test_cancel_cancelled_exact():
    row = sample(status="cancelled")
    assert cancel_appointment("T1", [row], patients, doctors, test_prices) == ("T1 -> REJECTED | Reason: Only pending appointments can be cancelled (current status: cancelled)", [row])


def test_process_cancelled_exact():
    assert process_appointment("T1", [sample(status="cancelled")], patients, doctors, test_prices) == ("T1 -> REJECTED | Reason: Appointment is cancelled", set())


def test_process_pending_exact():
    assert process_appointment("T1", [sample(status="pending")], patients, doctors, test_prices) == ("T1 -> REJECTED | Reason: Appointment is pending", set())


def test_process_twice_exact():
    rows = [sample()]
    first = process_appointment("T1", rows, patients, doctors, test_prices)
    assert first == ("T1 -> BILLED | Total: $4000.00", {"T1"})
    assert process_appointment("T1", rows, patients, doctors, test_prices, processed_ids=first[1]) == ("T1 -> REJECTED | Reason: Appointment ID was already processed", {"T1"})


def test_processed_ids_omitted_exact():
    assert process_appointment("T1", [sample()], patients, doctors, test_prices) == ("T1 -> BILLED | Total: $4000.00", {"T1"})


def test_duplicate_ids_in_reports_exact():
    rows = [sample(), sample()]
    assert generate_patient_report(rows, patients, doctors, test_prices)["patients"]["P001"]["appointments"] == 1


def test_patient_no_appointments_exact():
    assert generate_patient_report([], patients, doctors, test_prices)["patients"]["P001"] == {"appointments": 0, "completed": 0, "cancelled": 0, "total_charges": 0.0, "insurance_coverage": 0.0, "patient_paid": 0.0}


def test_doctor_no_appointments_exact():
    assert generate_doctor_report([], doctors, patients, test_prices)["doctors"]["D001"] == {"appointments": 0, "completed": 0, "cancelled": 0, "revenue": 0.0, "average_bill": 0.0}


def test_empty_patients_exact():
    assert generate_patient_report([], {}, doctors, test_prices)["patients"] == {}


def test_empty_doctors_exact():
    assert generate_doctor_report([], {}, patients, test_prices)["doctors"] == {}


def test_empty_appointments_exact():
    assert generate_clinic_report([], patients, doctors, test_prices)["total_appointments"] == 0


def test_inputs_not_mutated_exact():
    rows = [sample()]; original = deepcopy(rows)
    ids = {"prior"}; original_ids = set(ids)
    message, changed_ids = process_appointment("T1", rows, patients, doctors, test_prices, processed_ids=ids)
    cancel_appointment("T1", [sample(status="pending")], patients, doctors, test_prices)
    assert message == "T1 -> BILLED | Total: $4000.00"
    assert rows == original and ids == original_ids and changed_ids == {"prior", "T1"}


def test_calculate_total_exact():
    assert calculate_total(1.111, 2.222) == 3.33


def test_kwargs_options_exact():
    config = {"consultation_cover": 20.0, "test_cover": 50.0, "senior_discount": 10.0, "tax_rate": 0.0}
    bill = calculate_bill(10000.0, 10000.0, config, insurance=True, include_tests=False)
    assert bill["subtotal"] == 10000.0 and bill["insurance_coverage"]["total"] == 2000.0 and bill["total"] == 8000.0


def test_senior_discount_after_insurance_exact():
    bill = calculate_bill(10000.0, 10000.0, CLINIC_CONFIG, insurance=True, senior_discount=True)
    assert bill["insurance_coverage"]["total"] == 7000.0 and bill["senior_discount"] == 1300.0 and bill["total"] == 11700.0


def test_age_exactly_60_exact():
    local = deepcopy(patients); local["P001"]["age"] = 60; local["P001"]["insurance"] = False
    assert process_appointment("T1", [sample(tests=["ECG", "Blood Test"])], local, doctors, test_prices)[0] == "T1 -> BILLED | Total: $6750.00"


def test_insured_patients_list_exact():
    assert generate_patient_report([], patients, doctors, test_prices)["insured_patients"] == ["P001", "P003"]


def test_senior_patients_list_exact():
    assert generate_patient_report([], patients, doctors, test_prices)["senior_patients"] == ["P004"]


def test_no_completed_list_exact():
    assert generate_patient_report([], patients, doctors, test_prices)["no_completed_appointment"] == ["P001", "P002", "P003", "P004"]


def test_most_appointments_list_exact():
    rows = [sample(), sample(appointment_id="T2", patient_id="P002")]
    assert generate_patient_report(rows, patients, doctors, test_prices)["most_appointments"] == ["P001", "P002"]


def test_doctor_report_exact():
    assert generate_doctor_report(appointments, doctors, patients, test_prices)["doctors"]["D001"] == {"appointments": 2, "completed": 2, "cancelled": 0, "revenue": 13350.0, "average_bill": 6675.0}


def test_patient_report_exact():
    assert generate_patient_report(appointments, patients, doctors, test_prices)["patients"]["P001"] == {"appointments": 1, "completed": 1, "cancelled": 0, "total_charges": 7500.0, "insurance_coverage": 2250.0, "patient_paid": 5250.0}


def test_doctor_without_name_through_main():
    local = deepcopy(doctors)
    del local["D001"]["name"]
    output = StringIO()
    with redirect_stdout(output):
        main(doctor_data=local)
    assert "D001 (D001)" in output.getvalue()


def test_patient_without_name_through_main():
    local = deepcopy(patients)
    del local["P001"]["name"]
    output = StringIO()
    with redirect_stdout(output):
        main(patient_data=local)
    assert "P001 (P001)" in output.getvalue()


def test_doctor_numeric_name_through_main():
    local = deepcopy(doctors)
    local["D001"]["name"] = 123
    output = StringIO()
    with redirect_stdout(output):
        main(doctor_data=local)
    assert "123 (D001)" in output.getvalue()


def test_patient_numeric_name_through_main():
    local = deepcopy(patients)
    local["P001"]["name"] = 123
    output = StringIO()
    with redirect_stdout(output):
        main(patient_data=local)
    assert "123 (P001)" in output.getvalue()


def test_processed_ids_list_and_tuple():
    for processed in (["prior"], ("prior",)):
        message, updated = process_appointment("T1", [sample()], patients, doctors, test_prices, processed_ids=processed)
        assert message == "T1 -> BILLED | Total: $4000.00"
        assert updated == {"prior", "T1"}


def test_processed_ids_invalid():
    message, updated = process_appointment("T1", [sample()], patients, doctors, test_prices, processed_ids="prior")
    assert message == "T1 -> REJECTED | Reason: Processed IDs must be None, a set, list, or tuple"
    assert updated == set()
    message, updated = process_appointment("T1", [sample()], patients, doctors, test_prices, processed_ids=[[]])
    assert message == "T1 -> REJECTED | Reason: Processed IDs must contain hashable IDs"
    assert updated == set()


def test_custom_rate_precision():
    config = {"consultation_cover": 0, "test_cover": 0, "senior_discount": 0, "tax_rate": 12.5}
    bill = calculate_bill(0.04, 0, config)
    assert bill["tax"] == 0.01 and bill["total"] == 0.05


def test_dashboard_totals_exact():
    report = generate_clinic_report()
    assert (report["total_patients"], report["total_doctors"], report["total_appointments"], report["completed"], report["cancelled"], report["pending"]) == (4, 3, 4, 3, 1, 0)
    assert (report["consultation_revenue"], report["test_revenue"], report["insurance_coverage"], report["patient_revenue"]) == (12000.0, 4000.0, 2250.0, 13100.0)


def test_demo_none_tests_safe():
    output = StringIO()
    with redirect_stdout(output):
        main(appointment_data=[sample(tests=None)])
    assert "T1 -> REJECTED" in output.getvalue()


def test_amount_limit_safe():
    assert calculate_bill(10 ** 400) is None and calculate_bill(1e308) is None
    local_doctors = deepcopy(doctors); local_doctors["D001"]["fee"] = 10 ** 10
    local_prices = dict(test_prices); local_prices["ECG"] = 10 ** 10
    assert not validate_appointment(sample(), patients, local_doctors, local_prices)[0]


def test_mixed_report_keys_sort_safely():
    mixed_doctors = dict(doctors); mixed_doctors[5] = deepcopy(doctors["D001"])
    mixed_patients = dict(patients); mixed_patients[5] = deepcopy(patients["P001"])
    assert generate_doctor_report([], mixed_doctors, patients, test_prices)["doctors_by_revenue"]
    assert generate_patient_report([], mixed_patients, doctors, test_prices)["patients_by_spending"]
    assert _top({5: 2, "D001": 2}) == [5, "D001"]


def test_invalid_config_keeps_patient_completed_count():
    report = generate_patient_report([sample()], patients, doctors, test_prices, {})
    assert report["patients"]["P001"]["completed"] == 1


def test_default_senior_age_applies_discount():
    local = deepcopy(patients); local["P001"]["age"] = 60; local["P001"]["insurance"] = False
    row = sample()
    config = dict(CLINIC_CONFIG); config.pop("senior_age")
    message, _ = process_appointment("T1", [row], local, doctors, test_prices, config)
    assert "$4500.00" in message


def test_invalid_first_duplicate_skipped_consistently():
    rows = [sample(patient_id="PX"), sample()]
    message, _ = process_appointment("T1", rows, patients, doctors, test_prices)
    assert "BILLED" in message
    assert generate_patient_report(rows, patients, doctors, test_prices)["patients"]["P001"]["completed"] == 1


def test_report_totals_can_exceed_amount_limit():
    local_patients = {"P001": dict(patients["P001"], age=30, insurance=False)}
    local_doctors = {"D001": dict(doctors["D001"], fee=600000000)}
    rows = [sample(appointment_id="T1"), sample(appointment_id="T2")]
    config = {"consultation_cover": 0, "test_cover": 0, "senior_discount": 0, "tax_rate": 0, "currency": "$"}
    doctor = generate_doctor_report(rows, local_doctors, local_patients, {}, config)["doctors"]["D001"]
    patient = generate_patient_report(rows, local_patients, local_doctors, {}, config)["patients"]["P001"]
    clinic = generate_clinic_report(rows, local_patients, local_doctors, {}, config)
    assert doctor["revenue"] == 1200000000.0 and doctor["average_bill"] == 600000000.0
    assert patient["total_charges"] == 1200000000.0 and patient["patient_paid"] == 1200000000.0
    assert clinic["consultation_revenue"] == 1200000000.0 and clinic["patient_revenue"] == 1200000000.0


def test_reports_use_configured_currency():
    output = StringIO()
    with redirect_stdout(output):
        main(config=dict(CLINIC_CONFIG, currency="€"))
    assert "revenue €13350.00" in output.getvalue() and "charges €7500.00" in output.getvalue()


def test_invalid_currency_uses_default():
    for currency in (None, "", 7):
        config = dict(CLINIC_CONFIG, currency=currency)
        assert calculate_bill(100, config=config)["currency"] == CLINIC_CONFIG["currency"]
        output = StringIO()
        with redirect_stdout(output):
            main(config=config)
        assert f"revenue {CLINIC_CONFIG['currency']}13350.00" in output.getvalue()


def test_test_runner_reports_failures():
    def fail():
        raise AssertionError("expected")
    with redirect_stdout(StringIO()):
        assert run_tests([fail]) is False


def run_tests(test_cases=None):
    tests = [
        test_data_dollars_and_dicts, test_process_unknown_id, test_process_unavailable_doctor,
        test_non_boolean_flags, test_bad_price_and_non_list_tests, test_invalid_amount_rate_tax,
        test_cancel_returns_new_list, test_duplicate_ids_reports_and_past_visits,
        test_senior_insured_and_no_completed_lists, test_bad_records_do_not_crash_main,
        test_reports_use_dollar_values_and_sort_keys, test_invalid_patient_id_exact,
        test_invalid_doctor_id_exact, test_invalid_appointment_id_exact, test_invalid_test_exact,
        test_duplicate_test_exact, test_empty_tests_exact, test_non_list_tests_exact,
        test_bad_test_price_exact, test_negative_age_exact, test_text_age_exact,
        test_boolean_age_exact, test_boolean_fee_exact, test_boolean_amount_exact,
        test_non_boolean_insurance_exact, test_non_boolean_availability_exact, test_bad_rate_exact,
        test_tax_exact, test_invalid_status_exact, test_cancel_completed_exact,
        test_cancel_pending_exact, test_cancel_cancelled_exact, test_process_cancelled_exact,
        test_process_pending_exact, test_process_twice_exact, test_processed_ids_omitted_exact,
        test_duplicate_ids_in_reports_exact, test_patient_no_appointments_exact,
        test_doctor_no_appointments_exact, test_empty_patients_exact, test_empty_doctors_exact,
        test_empty_appointments_exact, test_inputs_not_mutated_exact, test_calculate_total_exact,
        test_kwargs_options_exact, test_senior_discount_after_insurance_exact,
        test_age_exactly_60_exact, test_insured_patients_list_exact, test_senior_patients_list_exact,
        test_no_completed_list_exact, test_most_appointments_list_exact, test_doctor_report_exact,
        test_patient_report_exact, test_dashboard_totals_exact,
        test_doctor_without_name_through_main, test_patient_without_name_through_main,
        test_doctor_numeric_name_through_main, test_patient_numeric_name_through_main,
        test_processed_ids_list_and_tuple, test_processed_ids_invalid, test_custom_rate_precision,
        test_demo_none_tests_safe, test_amount_limit_safe, test_mixed_report_keys_sort_safely,
        test_invalid_config_keeps_patient_completed_count, test_default_senior_age_applies_discount,
        test_invalid_first_duplicate_skipped_consistently, test_reports_use_configured_currency,
        test_invalid_currency_uses_default,
        test_test_runner_reports_failures, test_report_totals_can_exceed_amount_limit,
    ]
    if test_cases is not None:
        tests = test_cases
    failed = 0
    for test in tests:
        try:
            result = test()
            if result is False:
                print(f"FAIL: {test.__name__} - returned false")
                failed += 1
            else:
                print(f"PASS: {test.__name__}")
        except Exception as error:
            failed += 1; print(f"FAIL: {test.__name__} - {error}")
    print(f"Results: {len(tests) - failed} passed, {failed} failed")
    return failed == 0


if __name__ == "__main__":
    sys.exit(0 if run_tests() else 1)

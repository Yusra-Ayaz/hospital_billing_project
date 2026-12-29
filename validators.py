def validate_appointment(appointment, patients, doctors, test_prices, check_doctor_available=True):
    """Validate an appointment and related records."""
    if type(appointment) is not dict:
        return False, "appointment must be a dictionary"
    required = ("appointment_id", "patient_id", "doctor_id", "status", "tests")
    if any(key not in appointment for key in required):
        return False, "appointment is missing a required field"
    appointment_id, patient_id, doctor_id, status, tests = (appointment[key] for key in required)
    if not isinstance(appointment_id, str) or not appointment_id.strip():
        return False, "appointment ID is missing or invalid"
    if not isinstance(patient_id, str) or not patient_id.strip():
        return False, "patient ID is missing or invalid"
    if not isinstance(doctor_id, str) or not doctor_id.strip():
        return False, "doctor ID is missing or invalid"
    if status not in ("completed", "cancelled", "pending") or not isinstance(status, str):
        return False, "status must be completed, cancelled, or pending"
    if type(tests) is not list:
        return False, "tests must be a list"
    if type(patients) is not dict or type(doctors) is not dict or type(test_prices) is not dict:
        return False, "patient, doctor, and test data must be dictionaries"
    if type(check_doctor_available) is not bool:
        return False, "availability check flag must be boolean"
    patient = patients.get(patient_id)
    if type(patient) is not dict:
        return False, f"Patient {patient_id} does not exist"
    if any(key not in patient for key in ("name", "age", "city", "insurance")):
        return False, "patient record is missing a required field"
    if not isinstance(patient["name"], str) or not patient["name"].strip():
        return False, "patient name is invalid"
    if type(patient["age"]) is not int or not 0 <= patient["age"] <= 120:
        return False, "patient age must be an integer from 0 to 120"
    if not isinstance(patient["city"], str) or not patient["city"].strip():
        return False, "patient city is invalid"
    if type(patient["insurance"]) is not bool:
        return False, "patient insurance must be boolean"
    doctor = doctors.get(doctor_id)
    if type(doctor) is not dict:
        return False, f"Doctor {doctor_id} does not exist"
    if any(key not in doctor for key in ("name", "specialization", "fee", "available")):
        return False, "doctor record is missing a required field"
    if not isinstance(doctor["name"], str) or not doctor["name"].strip():
        return False, "doctor name is invalid"
    if not isinstance(doctor["specialization"], str) or not doctor["specialization"].strip():
        return False, "doctor specialization is invalid"
    fee = doctor["fee"]
    if type(fee) not in (int, float) or type(fee) is bool or fee != fee or fee < 0 or fee >= float("inf"):
        return False, "doctor fee must be a non-negative amount"
    if type(doctor["available"]) is not bool:
        return False, "doctor availability must be boolean"
    if check_doctor_available and not doctor["available"]:
        return False, "doctor is not available"
    if any(type(price) not in (int, float) or type(price) is bool or price != price or price < 0 or price >= float("inf") for price in test_prices.values()):
        return False, "test prices must be non-negative amounts"
    seen = set()
    for test in tests:
        if not isinstance(test, str) or test not in test_prices:
            return False, "appointment contains an invalid test"
        if test in seen:
            return False, "appointment contains duplicate tests"
        seen.add(test)
    return True, "valid appointment"

from billing import calculate_bill, calculate_test_charges
from data import CLINIC_CONFIG
from validators import validate_appointment


def _message(appointment_id, status, reason):
    return f"{appointment_id} -> {status} | Reason: {reason}"


def _copy_appointment(appointment):
    """Copy an appointment and its tests list."""
    copied = appointment.copy()
    if type(copied.get("tests")) is list:
        copied["tests"] = copied["tests"][:]
    return copied


def process_appointment(appointment_id, appointments, patients, doctors, test_prices, config=CLINIC_CONFIG, processed_ids=None):
    """Process an appointment found by ID and return updated processed IDs."""
    if processed_ids is None:
        seen = set()
    elif type(processed_ids) in (set, list, tuple):
        try:
            seen = set(processed_ids)
        except TypeError:
            return _message(str(appointment_id), "REJECTED", "Processed IDs must contain hashable IDs"), set()
    else:
        return _message(str(appointment_id), "REJECTED", "Processed IDs must be None, a set, list, or tuple"), set()
    if not isinstance(appointment_id, str) or type(appointments) is not list:
        return _message(str(appointment_id), "REJECTED", "Invalid appointment ID or appointments list"), seen
    matches = [item for item in appointments if type(item) is dict and item.get("appointment_id") == appointment_id]
    appointment = next((item for item in matches if validate_appointment(item, patients, doctors, test_prices, False)[0]), matches[0] if matches else None)
    if appointment is None:
        return _message(appointment_id, "REJECTED", "Appointment ID does not exist"), seen
    if appointment_id in seen:
        return _message(appointment_id, "REJECTED", "Appointment ID was already processed"), seen
    if appointment.get("status") == "cancelled":
        return _message(appointment_id, "REJECTED", "Appointment is cancelled"), seen
    if appointment.get("status") == "pending":
        return _message(appointment_id, "REJECTED", "Appointment is pending"), seen
    valid, reason = validate_appointment(appointment, patients, doctors, test_prices, True)
    if not valid:
        return _message(appointment_id, "REJECTED", reason), seen
    if appointment["status"] != "completed":
        return _message(appointment_id, "REJECTED", "Invalid appointment status"), seen
    patient, doctor = patients[appointment["patient_id"]], doctors[appointment["doctor_id"]]
    charges = calculate_test_charges(appointment["tests"], test_prices)
    senior_age = config.get("senior_age", CLINIC_CONFIG["senior_age"]) if type(config) is dict else CLINIC_CONFIG["senior_age"]
    senior = type(senior_age) is int and patient["age"] >= senior_age
    bill = calculate_bill(doctor["fee"], charges, config, insurance=patient["insurance"], senior_discount=senior)
    if bill is None:
        return _message(appointment_id, "REJECTED", "Invalid billing amount or rate"), seen
    seen.add(appointment_id)
    return f"{appointment_id} -> BILLED | Total: {bill['currency']}{bill['total']:.2f}", seen


def cancel_appointment(appointment_id, appointments, patients, doctors, test_prices):
    """Return a new appointment list with a pending record cancelled."""
    if type(appointments) is not list:
        return _message(str(appointment_id), "REJECTED", "Appointments must be a list"), []
    updated = []
    found = False
    result = _message(str(appointment_id), "REJECTED", "Appointment ID does not exist")
    for item in appointments:
        if type(item) is dict and item.get("appointment_id") == appointment_id:
            found = True
            valid, reason = validate_appointment(item, patients, doctors, test_prices, False)
            if not valid:
                result = _message(str(appointment_id), "REJECTED", reason)
                updated.append(_copy_appointment(item))
            elif item["status"] != "pending":
                result = _message(str(appointment_id), "REJECTED", f"Only pending appointments can be cancelled (current status: {item['status']})")
                updated.append(_copy_appointment(item))
            else:
                changed = _copy_appointment(item)
                changed["status"] = "cancelled"
                updated.append(changed)
                result = _message(str(appointment_id), "CANCELLED", "Appointment cancelled")
        elif type(item) is dict:
            updated.append(_copy_appointment(item))
        else:
            updated.append(item)
    return result, updated

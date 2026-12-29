# Hospital Appointment & Billing System

This project uses plain Python functions and dictionaries to validate appointments, calculate bills, and create reports. Appointment dictionaries contain `appointment_id`, `patient_id`, `doctor_id`, `status`, and `tests`. Doctor fees and test prices are dollar amounts; calculations round to two decimal places and return money as floats.

## Files

- `data.py`: sample patients, doctors, appointments, test prices, and configuration.
- `validators.py`, `billing.py`, and `appointments.py`: validation, billing, processing, and cancellation.
- `reports.py`: doctor, patient, and clinic summaries. Completed appointments remain included as past visits. Doctor revenue is patient payments plus insurance coverage.
- `main.py`: prints appointment results, the named doctor and patient report items, and an equals-bordered clinic dashboard. Its A005 and A006 examples run against copied appointment data.
- `tests.py`: plain assertion checks for the requested behavior.

Sample doctor fees are `$5000.00`, `$3000.00`, and `$2000.00`. The ECG, Blood Test, X-Ray, and MRI prices are `$1500.00`, `$1000.00`, `$2500.00`, and `$8000.00`.

## Run

```bash
python3 tests.py
python3 main.py
```

`process_appointment(appointment_id, appointments, ..., processed_ids=None)` looks up an appointment by ID and returns a message plus a new processed ID set. Omitting `processed_ids` starts with an empty set. `cancel_appointment(appointment_id, appointments, ...)` returns a message and a new appointment list.

Invalid monetary amounts, rates, test lists, or prices return `None` from billing helpers. Insurance and availability fields must be actual booleans.

Run `python3 tests.py` to execute 54 individual test cases covering validation, billing, processing, cancellation, reports, input preservation, and malformed data.

## LEGB scope notes

- **Local**: names inside the current function.
- **Enclosing**: names inside an outer function that contains the current function.
- **Global**: names defined at module level.
- **Built-in**: names provided by Python, such as `len` and `sum`.

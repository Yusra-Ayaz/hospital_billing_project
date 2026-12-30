# Design Notes

- Appointment records are dictionaries with `appointment_id`, `patient_id`, `doctor_id`, `status`, and `tests` fields.
- Fees and test prices are dollar amounts. Accepted monetary values and rates reject booleans; invalid amounts or rates return `None` from billing helpers. Billing calculations and report sums use integer cents internally and round percentage results half up. Function inputs and returned monetary values remain dollar floats.
- Functions validate before accessing related records. Malformed appointment records are skipped in reports and cannot stop `main.py` from completing.
- Functions do not mutate their input collections. Processing accepts `None`, sets, lists, or tuples for prior processed IDs and returns a fresh set; invalid collections and unhashable IDs are rejected safely. Cancellation returns a fresh appointment list and copies each appointment dictionary and its tests list.
- Processing locates the first valid record by appointment ID and bills only valid completed appointments with available doctors. Reports use the same valid-record rule. Cancellation changes only pending appointments.
- Reports deduplicate appointment IDs. Completed appointments remain in report totals as past visits. Doctor revenue and patient spending rankings use lambda sort keys.
- Billing applies insurance coverage, then senior discount, then tax. Each percentage is validated from 0 through 100. Amounts above $1,000,000,000 are rejected, and billing and patient reports share the configured senior age or the clinic default.
- Report labels use a record's `name` when present and otherwise use its ID.

## LEGB

- **Local** names are defined in the current function.
- **Enclosing** names are defined in an outer function that contains the current function.
- **Global** names are defined at module level.
- **Built-in** names are provided by Python, such as `len` and `sum`.

Functions use local parameters and values first, then enclosing function names, module-level global names, and built-ins. The modules read imported clinic configuration without changing it.

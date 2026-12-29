# Design Notes

- Appointment records are dictionaries with `appointment_id`, `patient_id`, `doctor_id`, `status`, and `tests` fields.
- Fees and test prices are dollar amounts. Accepted monetary values and rates reject booleans; invalid amounts or rates return `None` from billing helpers. Money calculations round to two decimal places and produce floats.
- Functions validate before accessing related records. Malformed appointment records are skipped in reports and cannot stop `main.py` from completing.
- Functions do not mutate their input collections. Processing returns a fresh processed ID set. Cancellation returns a fresh appointment list and copies each appointment dictionary and its tests list.
- Processing locates a record by appointment ID and bills only valid completed appointments with available doctors. Cancellation changes only pending appointments.
- Reports deduplicate appointment IDs. Completed appointments remain in report totals as past visits. Doctor revenue and patient spending rankings use lambda sort keys.
- Billing applies insurance coverage, then senior discount, then tax. Each percentage is validated from 0 through 100.

## LEGB

- **Local** names are defined in the current function.
- **Enclosing** names are defined in an outer function that contains the current function.
- **Global** names are defined at module level.
- **Built-in** names are provided by Python, such as `len` and `sum`.

Functions use local parameters and values first, then enclosing function names, module-level global names, and built-ins. The modules read imported clinic configuration without changing it.

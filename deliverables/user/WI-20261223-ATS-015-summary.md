# Independent review of simulated alerts and mixed reads

On 2026-12-23 KST the reviewer ran **48 monitor tests and 10 mixed read tests** on Windows. All passed after the corrections.

- Deleting the weekly marker and claims after an interrupted delivery allowed another attempt. Only the process that creates the disposable journal can claim alerts now. Reopening is read-only. If SQLite rejects the first receipt, all seven attempts remain consumed and all seven replies remain unknown.
- The read rehearsal accepted a catalog embedded in a forbidden response and a response shorter than its declared length. It now checks the expected denial, response length and integer IDs. The tests independently specify all seven read cases and check that a timeout stops the next wave.

These checks used synthetic dates, temporary SQLite files and simulated HTTP responses. Loss of the entire journal file remains outside the replay guarantee. No external receipt, live workload, seven elapsed days or production readiness was established. Release execution belongs to WI014.

[Evidence and rollback](../agent/WI-20261223-ATS-015-evidence-pack.md) · [Approved scope](REQ-20261223-ATS-001.md)

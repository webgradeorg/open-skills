# Bug Documentation — worked examples

Short synthetic cases showing expected judgment. They are illustrations, not test fixtures or real tickets.

## 1. Catch: report with steps but no expected result or environment
"Export button does nothing. Steps: open Reports → click Export."
- Fill `assets/BUG-REPORT.md`. Keep the reporter's steps as written.
- Mark **Expected behavior**, **Affected environment / version** and **Evidence** as `unknown — requested from reporter`.
- Do not invent an expected result (e.g. "a CSV downloads") unless a spec or the reporter states it.
- Ask for: app version, browser/OS, account role, and any console error or network response.

## 2. Reject: demanding irrelevant evidence
A ticket for a UI copy typo ("Recieve updates") is complete apart from a stack trace.
- A missing stack trace is **not** a gap here. Nothing failed at runtime.
- The record is complete with: location (page and element), expected vs actual text, version, and a screenshot or selector.

## 3. Edge case: conflicting reproduction reports
Reporter A: "only in Chrome 131." Reporter B: "also happens in Firefox." Neither gave a version for Firefox.
- Record both as **reported**, each with its source. Do not merge them into one claim.
- Track reproduction status per environment: Chrome 131 = reproduced by triage (if it was), Firefox = reported, not reproduced, version unknown.
- Add an open question asking B for the Firefox version and steps.

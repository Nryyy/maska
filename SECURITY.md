# Security policy

maska is a privacy tool, so a detection gap is a security issue: if the module
lets a kind of personal data through unmasked, other people's data reaches an LLM
provider.

## Reporting

**Do not open a public issue** for:

- a way to make personal data pass through `mask()` unmasked that most users would hit;
- a way to make `unmask()` restore data into the wrong place or leak another mapping;
- the HTTP service logging or echoing texts or mappings.

Report it privately instead: **Security → Report a vulnerability** on the GitHub
repository (private vulnerability reporting). You will get a reply within 7 days.

Single missed names or false positives in ordinary text are not security issues;
use the "Missed entity" or "False positive" issue templates for those.

**Never include real personal data in a report.** Replace it with invented values
that have the same shape (same length, same format, valid check digit if relevant).

## Supported versions

Only the latest release gets fixes.

## Scope and limits

maska does pseudonymization, not anonymization. Context such as job titles,
places and dates can still identify a person. That limit is documented in the README
and is not a vulnerability.

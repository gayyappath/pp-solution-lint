# Security policy

pplint reads files in a folder you point it at. It makes no network calls and
does not run code from the solution it reads. XML is parsed with `defusedxml`
and YAML with `safe_load`.

## Supported versions

Only the latest release is supported while the project is at 0.x.

## Reporting a vulnerability

Please do not put exploit details in a public issue. Open an issue titled
"Security concern" with no sensitive details, and the maintainer will arrange a
private way to receive the report.

This is a one-person project, so replies may take a few days.

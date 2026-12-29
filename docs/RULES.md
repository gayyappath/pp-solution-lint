# Rules

Severity: error fails the build by default, warning and info do not (change with `fail_on` or `--fail-on`). All Learn links are on learn.microsoft.com.

| ID | Check | Default | Why | Source |
|---|---|---|---|---|
| PPL000 | No `solutions/*/solution.yml` and no `Other/Solution.xml` or `Other/Customizations.xml` | error | Nothing to check | Layout rules in /power-platform/alm/solution-packager-tool |
| PPL001 | YAML manifest files sit at the folder root | error | The pack tools fall back to XML and report a misleading missing `Customizations.xml` error | /power-platform/alm/solution-packager-tool (Troubleshooting) |
| PPL002 | A required manifest is missing: `solution.yml`, `solutioncomponents.yml`, `rootcomponents.yml`, `missingdependencies.yml` (YAML) or `Other/Solution.xml`, `Other/Customizations.xml` (XML) | error | Required folder structure | /power-platform/alm/solution-source-control-yaml-format |
| PPL003 | `publishers/` or `publishers/<name>/publisher.yml` missing | error | `solutions/` and `publishers/` are required in the YAML layout | same |
| PPL004 | A path in `solutioncomponents.yml` does not exist, is absolute or contains `..` | error | Pack still exits 0 but silently omits the component | same ("Verify the folder before packing") |
| PPL005 | Deferred. A component in `rootcomponents.yml` has no source folder | n/a | Pack warns and omits it, exit code 0 | /power-platform/alm/solution-packager-tool (Troubleshooting). Not implemented until the file format is confirmed. |
| PPL006 | More than one publisher under `publishers/` | info | Best practice is to keep publishers to a minimum | /dynamics365/guidance/implementation-guide/application-lifecycle-management-product |
| PPL007 | Environment variable current or default value over 2,000 characters, or schema or display name over 100 | error | Limits are not validated by Dataverse for values set through code | /power-apps/maker/data-platform/environmentvariables |
| PPL008 | Environment variable name is `$authentication` or `$connection` | error | Reserved for flows; flow save is blocked | same |
| PPL009 | Duplicate environment variable display names | warning | Hard to tell apart and reference | same |
| PPL010 | Definition carries a default value | info | Most ALM scenarios don't need one, and with only a default set the import does not prompt for a value | /troubleshoot/power-platform/dataverse/working-with-solutions/dataverse-environment-variables |
| PPL011 | Deployment settings JSON has an empty `Value` or `ConnectionId` | warning, error with `--ci` | Automated import needs these filled for the target | /power-platform/alm/conn-ref-env-variables-build-tools |
| PPL012 | Committed environment variable current values are non-empty | warning, off by default | Policy rule. Target values are normally supplied per environment at deployment. The Learn source is Power Pages specific. | /power-platform/alm/power-pages/environment-specific-values |
| PPL013 | `Other/Solution.xml` version is not four numeric parts, for example `1.0.0.0` (XML layout only) | warning | Documented solution version format | /power-platform/alm/solution-api (Create an unmanaged solution) |
| PPL014 | Publisher is the environment's default publisher, found by unique name starting `DefaultPublisher` or display name starting `Default Publisher for` (XML layout only) | warning | Microsoft recommends your own publisher for solutions you deploy | /power-platform/alm/solution-concepts-alm (Solution publisher) |
| PPL015 | A deployment settings `EnvironmentVariables` entry names a schema name with no matching definition in the folder. Skipped when the folder holds no definitions | info | Likely a typo or an entry for another solution | Same structure as PPL011 |

## Deferred ideas
Managed flag in source (not yet confirmed in Microsoft docs), YAML-layout versions of PPL013 and PPL014 (field names in `solution.yml` and `publisher.yml` not yet confirmed), connection reference cross-checks, SARIF output and a GitHub Action wrapper. These need field names or formats confirmed against public samples first.

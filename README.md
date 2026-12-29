# pp-solution-lint

Offline ALM checks for **unpacked Power Platform solution folders**. It reads the files in your repo and fails a build on common mistakes. It needs no sign-in, no tenant and no service call.

> Status: early version (0.2.0). Independent project. Not affiliated with or endorsed by Microsoft.

## Why

Some solution problems only show up late: a component path that no longer exists (the pack tool still exits 0 and silently leaves the component out), YAML manifests in the wrong folder, environment variable values over the documented limits, or a deployment settings file with empty connection IDs. This tool catches those in seconds on every pull request.

It does **not** replace Microsoft's Solution Checker, which analyses solution content against best-practice rules through a service. `pplint` only checks repo structure and deployment files, and knows nothing about any target environment.

## Install

Not on PyPI yet. Install straight from GitHub (Python 3.10 or newer):

```bash
python -m pip install git+https://github.com/gayyappath/pp-solution-lint.git
```

## Try it in 30 seconds

The repo has two small hand-made example folders (not exports of any real solution):

```bash
git clone https://github.com/gayyappath/pp-solution-lint.git
cd pp-solution-lint
pplint check examples/xml-with-issues
```

```text
Other/Solution.xml: WARNING PPL013 Solution version '1.0' is not in the documented major.minor.build.revision format, for example 1.0.0.0
Other/Solution.xml: WARNING PPL014 Solution uses the environment's default publisher. Microsoft recommends your own publisher for solutions you deploy.
environmentvariabledefinitions/new_ApiUrl/environmentvariabledefinition.xml: INFO PPL010 new_ApiUrl has a default value. ...

layout: xml | 0 error(s), 2 warning(s), 1 info
```

## Use in GitHub Actions

```yaml
- uses: actions/checkout@v4
- uses: gayyappath/pp-solution-lint@main
  with:
    path: path/to/unpacked/solution
    # settings: deploymentSettings.json   (optional, one file per line)
    # ci: "true"                          (empty settings values become errors)
```

The action installs `pplint` from the same checkout and runs it. It never signs in or calls a service. Until there is a tagged release, `@main` is the only ref; pin a commit SHA if you want a fixed version.

## Use

```bash
pplint check path/to/unpacked/solution
pplint check path/to/solution --settings deploymentSettings.json --ci
pplint check path/to/solution --format json
pplint rules
```

Exit codes: `0` clean, `1` findings at or above the threshold (default: error), `2` usage or config error.

Options: `--settings FILE` (repeatable), `--ci` (empty settings values become errors), `--format text|json`, `--config FILE`, `--fail-on info|warning|error`.

## Supported layouts

| Layout | Detected by | Support |
|---|---|---|
| YAML source control format | `solutions/*/solution.yml` | Full |
| XML (legacy) | `Other/Solution.xml` and `Other/Customizations.xml` | Detection, file-presence checks, solution version and publisher checks, environment variable rules |

## Rules

| ID | Default | Check |
|---|---|---|
| PPL000 | error | No recognised solution layout |
| PPL001 | error | YAML manifest files at the folder root instead of `solutions/<name>/` |
| PPL002 | error | Required manifest file missing |
| PPL003 | error | `publishers/` folder or `publisher.yml` missing |
| PPL004 | error | A path listed in `solutioncomponents.yml` does not exist (or leaves the folder) |
| PPL005 | deferred | Component in `rootcomponents.yml` has no source folder |
| PPL006 | info | More than one publisher |
| PPL007 | error | Environment variable value over 2,000 characters, or name over 100 |
| PPL008 | error | Environment variable uses a reserved name (`$authentication`, `$connection`) |
| PPL009 | warning | Duplicate environment variable display names |
| PPL010 | info | Environment variable definition has a default value |
| PPL011 | warning (error with `--ci`) | Deployment settings file has empty `Value` or `ConnectionId` entries |
| PPL012 | warning, **off by default** | Environment variable current values committed to source control |
| PPL013 | warning | Solution version is not `major.minor.build.revision` (XML layout) |
| PPL014 | warning | Solution uses the default publisher (XML layout) |
| PPL015 | info | Deployment settings entry matches no environment variable definition in the folder |

Each rule's reason and Microsoft Learn source is in [docs/RULES.md](docs/RULES.md).

## Configuration

Create `.pplint.yml` in the solution folder (see `.pplint.example.yml`) to disable rules, turn on PPL012, change severities or set `fail_on`.

## Known limits

- Environment variable files are read tolerantly by their documented column names (`schemaname`, `defaultvalue`, `displayname`, and `schemaname`/`value` in the values JSON). The exact file layout is not fully specified in Microsoft's docs, so please open an issue with an anonymised sample if a file isn't picked up.
- The legacy XML layout gets only the manifest checks listed below (PPL013, PPL014). Other component types are not inspected.
- The YAML layout has so far only been tested on hand-built fixtures, because no public sample repo using it was found. Reports from real solutions are welcome.
- PPL005 is deferred until the `rootcomponents.yml` format is confirmed.
- Symlinks are never followed and files over 20 MB are skipped, with a note on stderr.

## Safety

`pplint` only reads files. It never connects to a tenant, never runs solution code, parses XML with `defusedxml`, and loads YAML with `safe_load`.

## Contributing and license

See [CONTRIBUTING.md](CONTRIBUTING.md). Licensed under the [MIT License](LICENSE).

# Changelog

## Unreleased
- GitHub Action wrapper (`action.yml`), with a CI job that runs it on an example folder.
- Two hand-made example folders under `examples/`, covered by a test so they stay accurate.
- Issue templates for bugs and rule requests.
- README: install from GitHub, a 30-second try-it example, and Action usage.

## 0.2.0 (unreleased)
- New rules PPL013 (solution version format) and PPL014 (default publisher) for the XML layout, PPL015 (settings entry with no matching environment variable definition).
- Field names for the XML manifest were checked against unpacked public sample solutions.
- README states plainly that the YAML layout has only been tested on hand-built fixtures.

## 0.1.0 (unreleased)
- First version: `pplint check` and `pplint rules`.
- Rules PPL000 to PPL004, PPL006 to PPL012. PPL005 is documented but deferred.
- YAML source control layout fully supported; XML (legacy) layout gets detection and file-presence checks only.
- Text and JSON output, `.pplint.yml` config, `--ci` and `--fail-on`.

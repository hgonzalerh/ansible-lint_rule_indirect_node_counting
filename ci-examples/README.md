# CI examples

These are reference pipelines showing how to enforce the `no-dynamic-add-host`
rule as a required check in three CI systems. They are **for reading and
copying**: none of them runs in this repository.

| CI system | Example | Runs on | Where findings appear |
|-----------|---------|---------|-----------------------|
| GitHub Actions | [`github-actions/ansible-lint.yml`](github-actions/ansible-lint.yml) | GitHub-hosted `ubuntu-24.04` runner | Job log, **Security › Code scanning** and inline PR annotations (SARIF) |
| GitLab CI/CD | [`gitlab/.gitlab-ci.yml`](gitlab/.gitlab-ci.yml) | GitLab.com hosted runner `saas-linux-small-amd64`, image `python:3.14` | Job log, merge request **Code Quality** widget |
| Azure Pipelines | [`azure-pipelines/azure-pipelines.yml`](azure-pipelines/azure-pipelines.yml) | Microsoft-hosted `ubuntu-24.04` agent | Job log, SARIF in the `CodeAnalysisLogs` pipeline artifact |

All three share [`requirements-lint.txt`](requirements-lint.txt), which pins the
versions of ansible-lint and of this rule.

## How to adopt one

1. Copy `requirements-lint.txt` to the root of your Ansible content repository.
2. Copy the example for your CI system to the location it expects:
   - GitHub Actions: `.github/workflows/ansible-lint.yml`
   - GitLab: `.gitlab-ci.yml` at the project root (or merge the `ansible-lint`
     job into your existing one)
   - Azure Pipelines: any path (for example `azure-pipelines.yml`), then create
     a pipeline from that file
3. Make the job **required** before merging:
   - GitHub: branch protection rule or ruleset → *Require status checks to pass*
   - GitLab: *Settings › Merge requests › Pipelines must succeed*
   - Azure Repos: branch policy on `main` → *Build validation* (Required)
4. Review the commit or tag pinned in `requirements-lint.txt`, and bump it
   deliberately when you want a newer version of the rule.

## What every example does

Each pipeline follows the same four steps, so you can compare them side by side:

1. **Install:** `pip install -r requirements-lint.txt` installs ansible-lint and
   the custom rule. The rule installs into `ansiblelint/rules/custom/`, where
   ansible-lint discovers it automatically alongside the built-in rules.
2. **Verify:** `ansible-lint -L` must list `no-dynamic-add-host`. If the install
   ever stops registering the rule, the pipeline fails instead of passing
   without checking anything.
3. **Lint:** `ansible-lint` runs every enabled rule, including the custom one.
   A non-zero exit code fails the job. To run *only* the custom rule, add
   `-t no-dynamic-add-host`.
4. **Report:** results are published even when linting fails. ansible-lint
   writes SARIF (`--sarif-file`) for GitHub and Azure, and the `codeclimate`
   format (`-f codeclimate`) for GitLab, whose Code Quality report expects it.

## Best practices used

- **Pinned dependencies.** ansible-lint is pinned to an exact version and the
  rule to a commit SHA, so a pipeline gives the same result until you change a
  pin. GitHub Actions are pinned to commit SHAs with the version in a comment,
  as GitHub's security hardening guide recommends. Dependabot or Renovate can
  keep all of these pins current.
- **Least privilege.** The GitHub workflow's token is read-only, except for
  `security-events: write` to upload SARIF, and checkout does not keep
  credentials.
- **Dependency caching** keyed on `requirements-lint.txt`, so the cache
  refreshes whenever a pin changes.
- **Explicit OS images** (`ubuntu-24.04` rather than `ubuntu-latest`), so runs
  don't change when the provider moves the `latest` label.
- **Timeouts and cancellation** of superseded runs, so stuck or outdated runs
  don't use up CI minutes.
- **No duplicate GitLab pipelines.** `workflow:rules` runs merge request
  pipelines when an MR is open, and branch pipelines otherwise.
- **Current syntax only.** GitLab examples use `rules` and `default:` rather
  than the deprecated `only`/`except` and top-level `image`/`cache`.

Versions were current as of December 2026: ansible-lint 26.11.1, Python 3.14,
`actions/checkout` v7.0.1, `actions/setup-python` v7.1.0,
`github/codeql-action` v4.39.6.

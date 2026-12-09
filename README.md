# Custom Ansible Lint Rule: `no-dynamic-add-host`

A custom [ansible-lint](https://ansible.readthedocs.io/projects/lint/) rule that flags usage of the `add_host` module when it is likely to create new managed nodes in memory that were absent from the starting inventory.

## Rule Details

- **Rule ID:** `no-dynamic-add-host`
- **Severity:** `MEDIUM`
- **Tags:** `security`, `inventory`
- **Description:** Usage of `add_host` likely creates new managed nodes in memory that were absent in the starting inventory.

### Logic

The rule inspects all tasks invoking `add_host`, `ansible.builtin.add_host`, or `ansible.legacy.add_host`. It flags any task **except** those where the `name` (or its alias `hostname`) parameter evaluates strictly to `{{ inventory_hostname }}` (accounting for YAML quoting, block scalars, free-form syntax, and Jinja2 whitespace controls).

#### Compliant Examples

```yaml
- name: Add existing host to an in-memory group
  ansible.builtin.add_host:
    name: "{{ inventory_hostname }}"
    groups: webservers

- name: Using hostname alias and Jinja2 whitespace control
  ansible.builtin.add_host:
    hostname: "{{- inventory_hostname -}}"
    groups: webservers
```

#### Non-Compliant Examples

```yaml
- name: Dynamically add a hardcoded host
  ansible.builtin.add_host:
    name: "10.0.0.5"
    groups: dynamic_hosts

- name: Dynamically add a host from a variable or composite string
  ansible.builtin.add_host:
    name: "{{ inventory_hostname }}.example.com"
    groups: dynamic_hosts
```

## Recommended Use

This rule is best used within CI/CD pipelines, GitHub Actions, or other automated validation workflows for Ansible content. Running it as a required check before merging or deploying playbooks helps prevent executing code that could inadvertently trigger **Ansible Automation Platform (AAP) indirect node counting**, protecting your organization from exceeding subscription limits or incurring unexpected charges in Cloud Managed AAP.

Ready-to-copy pipeline examples for **GitHub Actions**, **GitLab CI/CD** and **Azure Pipelines** are in [`ci-examples/`](ci-examples/README.md).

## Repository Structure

```text
.
├── __init__.py                       # Package marker
├── NoDynamicAddHostRule.py           # Custom ansible-lint rule implementation
├── pyproject.toml                    # Python packaging and pytest configuration
├── README.md
├── ci-examples/                      # Example pipelines (not run in this repo)
│   ├── README.md
│   ├── requirements-lint.txt         # Pinned ansible-lint + this rule
│   ├── github-actions/ansible-lint.yml
│   ├── gitlab/.gitlab-ci.yml
│   └── azure-pipelines/azure-pipelines.yml
└── tests/
    └── test_no_dynamic_add_host.py   # Pytest suite covering YAML & Jinja2 edge cases
```

## Requirements

- Python 3.10+
- `ansible-lint` (installed automatically when installing this package via `pip`)
- `pytest` (optional, for running the test suite)

## Installation

Install the package directly from Git using `pip` (this installs the rule into `ansiblelint.rules.custom` so `ansible-lint` discovers it automatically):

```bash
pip install git+https://github.com/hgonzalerh/ansible-lint_rule_indirect_node_counting.git
```

Or install from a local clone of this repository:

```bash
pip install .
```

To also install the test dependencies (`pytest`) for development:

```bash
pip install -e ".[test]"
```

> **Note:** An editable install (`pip install -e`) is not picked up by
> `ansible-lint`'s automatic discovery, because `ansible-lint` scans the
> `ansiblelint/rules/custom/` directory on disk and an editable install does not
> place files there. When developing, either use a regular install
> (`pip install ".[test]"`) or point `ansible-lint` at the repository with `-r`
> (see [Without Installing](#without-installing-command-line)).

Verify that `ansible-lint` registered the rule:

```bash
ansible-lint -L | grep no-dynamic-add-host
```

## Usage

### Automatic Discovery (Recommended)

When installed via `pip`, the rule is enabled automatically alongside the built-in rules. Run `ansible-lint` as usual:

```bash
ansible-lint playbook.yml
```

### Without Installing (Command Line)

If you prefer not to install the package, pass the repository directory to `ansible-lint` using the `-r` flag:

```bash
ansible-lint -r /path/to/this/repo playbook.yml
```

### Without Installing (`.ansible-lint`)

Alternatively, add the repository path to `rulesdir` in your project's `.ansible-lint` configuration file:

```yaml
---
rulesdir:
  - /path/to/this/repo
```

## Running Tests

Install the test dependencies (`pip install -e ".[test]"`) and run `pytest` from the repository root:

```bash
pytest -v
```

## Enforcing in Ansible Automation Platform (AAP)

Because AAP OPA Policy Enforcement evaluates job launch metadata rather than playbook source code, enforce this rule end-to-end by:

1. Installing this package in your CI environment (`pip install git+https://github.com/hgonzalerh/ansible-lint_rule_indirect_node_counting.git`) and running `ansible-lint` as a required status check on pull requests to your protected branches.
2. Configuring an AAP OPA Rego policy to restrict Job Templates to only execute playbooks from those approved repositories and protected branches.

## Author & Acknowledgments

- **Author:** Hugo F. Gonzalez ([@hgonzalerh](https://github.com/hgonzalerh))
- **AI Disclaimer:** This rule, test suite, and documentation were developed with the assistance of Gemini Neon.

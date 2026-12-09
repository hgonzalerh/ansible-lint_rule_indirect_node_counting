# Custom Ansible Lint Rule: `no-dynamic-add-host`

A custom [ansible-lint](https://ansible.readthedocs.io/projects/lint/) rule that flags usage of the `add_host` module when it is likely to create new managed nodes in memory that were absent from the starting inventory.

## Rule Details

* **Rule ID:** `no-dynamic-add-host`
* **Severity:** `MEDIUM`
* **Tags:** `security`, `inventory`
* **Description:** Usage of `add_host` likely creates new managed nodes in memory that were absent in the starting inventory.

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

## Repository Structure

```text
.
├── NoDynamicAddHostRule.py       # Custom ansible-lint rule implementation
├── test_no_dynamic_add_host.py   # Pytest suite covering YAML & Jinja2 edge cases
└── README.md
```

## Requirements

* Python 3.10+
* `ansible-lint`
* `pytest` (for running the test suite)

```bash
pip install ansible-lint pytest
```

## Usage

### Command Line

Pass the directory containing `NoDynamicAddHostRule.py` to `ansible-lint` using the `-r` flag:

```bash
ansible-lint -r /path/to/this/repo playbook.yml
```

### Configuration File (`.ansible-lint`)

To load the rule automatically in your Ansible project, add the path to `rulesdir` in your `.ansible-lint` file:

```yaml
---
rulesdir:
  - /path/to/this/repo
```

## Running Tests

Run the `pytest` suite to verify all YAML, module namespace, and Jinja2 edge cases:

```bash
pytest -v test_no_dynamic_add_host.py
```

## Enforcing in Ansible Automation Platform (AAP)

Because AAP OPA Policy Enforcement evaluates job launch metadata rather than playbook source code, enforce this rule end-to-end by:

1. Running `ansible-lint -r /path/to/this/repo` as a required CI status check on pull requests to your protected branches.
2. Configuring an AAP OPA Rego policy to restrict Job Templates to only execute playbooks from those approved repositories and protected branches.


## Author & Acknowledgments

* **Author:** Hugo F. Gonzalez ([@hgonzalerh](https://github.com/hgonzalerh))
* **AI Disclaimer:** This rule, test suite, and documentation were developed with the assistance of Gemini Neon.
* 

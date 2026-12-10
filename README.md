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

- `ansible-lint` 6.22 or newer (tested with 6.22, 24.12, 25.6 and 26.11)
- Python 3.10+ (for installing with `pip`)
- `git` (to download the rule)
- `pytest` (optional, for running the test suite)

## Installation

There are two ways to add the rule. Pick the one that matches how you run
`ansible-lint`:

| Your situation | Use |
|----------------|-----|
| A Python virtual environment, a CI job, or a container image you build | [Install with `pip`](#install-with-pip) |
| An `ansible-lint` that is already installed system-wide or by a package manager (RPM/`dnf`, `apt`, `pipx`, ...) | [Add the rule to an existing `ansible-lint`](#add-the-rule-to-an-existing-ansible-lint) |

### Install with `pip`

Inside a virtual environment, install the package directly from Git. This also
installs `ansible-lint` if needed, and places the rule in
`ansiblelint/rules/custom/`, where `ansible-lint` discovers it automatically:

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
> (`pip install ".[test]"`) or point `ansible-lint` at the repository with
> `-r /path/to/this/repo -R` (see [Option C](#option-c-a-single-run)).

Then [verify the installation](#verify-the-installation).

### Add the rule to an existing `ansible-lint`

Use this when `ansible-lint` is already installed system-wide (for example from
an RPM) and you want to add this rule to the checks you already run. It needs
no root access and does not touch the installed `ansible-lint`.

> **Do not use `pip install` on top of a system/RPM `ansible-lint`.**
> `pip install --user` is not discovered (automatic discovery only looks next to
> `ansible-lint`'s own files), and it also installs a second copy of
> `ansible-lint` in your home directory that silently takes over from the
> system one. `sudo pip install` writes into files owned by the package manager.

**Step 1: download the rule** to a permanent location:

```bash
mkdir -p ~/.local/share/ansible-lint-rules
git clone https://github.com/hgonzalerh/ansible-lint_rule_indirect_node_counting.git \
    ~/.local/share/ansible-lint-rules/no_dynamic_add_host
```

**Step 2: tell `ansible-lint` about it**, using one of these options.

#### Option A: all your projects (recommended)

Add this line to `~/.bashrc` (or `~/.zshrc`), then open a new terminal:

```bash
export ANSIBLE_LINT_CUSTOM_RULESDIR="$HOME/.local/share/ansible-lint-rules"
```

From then on, a plain `ansible-lint` runs the built-in rules **plus** this one,
in every project. Point the variable at the **parent** folder
(`ansible-lint-rules`): `ansible-lint` loads every rule folder inside it, so
you can add other custom rules there too.

#### Option B: one project, shared with the team

Add this to the project's `.ansible-lint` file, alongside any settings already
there:

```yaml
---
rulesdir:
  - ~/.local/share/ansible-lint-rules/no_dynamic_add_host
use_default_rules: true
```

Everyone who lints the project needs to have done Step 1 at the same path.

#### Option C: a single run

```bash
ansible-lint -r ~/.local/share/ansible-lint-rules/no_dynamic_add_host -R playbook.yml
```

> **Keep the built-in rules.** On its own, `-r` (or `rulesdir`) **replaces**
> `ansible-lint`'s built-in rules, so only this rule would run and every other
> check would be silently switched off. Always pair `-r` with `-R`, and
> `rulesdir` with `use_default_rules: true`, as shown above.

**To update the rule later:**

```bash
git -C ~/.local/share/ansible-lint-rules/no_dynamic_add_host pull
```

To remove it, delete the folder and remove the `export` line or the
`.ansible-lint` entries.

### Verify the installation

```bash
ansible-lint --nocolor -L | grep no-dynamic-add-host
```

The expected output is
`- no-dynamic-add-host Usage of add_host likely creates new managed nodes in memory.`
(with Option C, add the same `-r ... -R` flags to this command).

## Usage

Once the rule is installed or configured as above, run `ansible-lint` as usual.
The rule runs alongside the built-in rules:

```bash
ansible-lint playbook.yml
```

Any `add_host` task whose `name` (or `hostname`) is not exactly
`{{ inventory_hostname }}` is reported as `no-dynamic-add-host`.

| To... | Do this |
|-------|---------|
| Allow one specific task | Add `# noqa: no-dynamic-add-host` at the end of the task's first line, e.g. `- name: Provision temporary bastion  # noqa: no-dynamic-add-host` |
| Report it as a warning instead of a failure | Add `warn_list: [no-dynamic-add-host]` to `.ansible-lint` |
| Run only this rule | `ansible-lint -t no-dynamic-add-host` |

For CI pipelines that enforce the rule, see [`ci-examples/`](ci-examples/README.md).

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

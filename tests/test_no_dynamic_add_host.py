"""Pytest suite for NoDynamicAddHostRule covering YAML and Jinja2 edge cases."""

from __future__ import annotations

import inspect
from pathlib import Path
from textwrap import dedent

import pytest
from ansiblelint.app import get_app
from ansiblelint.rules import RulesCollection
from ansiblelint.runner import Runner

from NoDynamicAddHostRule import NoDynamicAddHostRule


@pytest.fixture(name="rules_collection")
def fixture_rules_collection() -> RulesCollection:
    """Return a RulesCollection containing only NoDynamicAddHostRule."""
    # Newer ansible-lint releases require an ``app`` argument; older ones
    # do not accept it.
    if "app" in inspect.signature(RulesCollection.__init__).parameters:
        collection = RulesCollection(app=get_app(offline=True))
    else:
        collection = RulesCollection()
    collection.register(NoDynamicAddHostRule())
    return collection


def run_rule_on_yaml(
    tmp_path: Path,
    rules_collection: RulesCollection,
    playbook_yaml: str,
) -> list:
    """Write a temporary playbook and run ansible-lint against it."""
    playbook = tmp_path / "playbook.yml"
    playbook.write_text(dedent(playbook_yaml).lstrip(), encoding="utf-8")
    runner = Runner(str(playbook), rules=rules_collection)
    return [m for m in runner.run() if m.rule.id == NoDynamicAddHostRule.id]


VALID_CASES = [
    pytest.param(
        """
        ---
        - name: Test play
          hosts: all
          tasks:
            - name: Double-quoted standard Jinja2
              ansible.builtin.add_host:
                name: "{{ inventory_hostname }}"
                groups: web
        """,
        id="double-quoted-fqcn",
    ),
    pytest.param(
        """
        ---
        - name: Test play
          hosts: all
          tasks:
            - name: Single-quoted short module name
              add_host:
                name: '{{ inventory_hostname }}'
                groups: web
        """,
        id="single-quoted-short-name",
    ),
    pytest.param(
        """
        ---
        - name: Test play
          hosts: all
          tasks:
            - name: Legacy namespace
              ansible.legacy.add_host:
                name: "{{ inventory_hostname }}"
                groups: web
        """,
        id="legacy-namespace",
    ),
    pytest.param(
        """
        ---
        - name: Test play
          hosts: all
          tasks:
            - name: No inner whitespace in Jinja2
              ansible.builtin.add_host:
                name: "{{inventory_hostname}}"
                groups: web
        """,
        id="jinja-no-whitespace",
    ),
    pytest.param(
        """
        ---
        - name: Test play
          hosts: all
          tasks:
            - name: Extra inner and outer whitespace
              ansible.builtin.add_host:
                name: "  {{   inventory_hostname   }}  "
                groups: web
        """,
        id="jinja-extra-whitespace",
    ),
    pytest.param(
        """
        ---
        - name: Test play
          hosts: all
          tasks:
            - name: Jinja2 whitespace control markers
              ansible.builtin.add_host:
                name: "{{- inventory_hostname -}}"
                groups: web
        """,
        id="jinja-whitespace-control-minus",
    ),
    pytest.param(
        """
        ---
        - name: Test play
          hosts: all
          tasks:
            - name: Jinja2 plus whitespace control markers
              ansible.builtin.add_host:
                name: "{{+ inventory_hostname +}}"
                groups: web
        """,
        id="jinja-whitespace-control-plus",
    ),
    pytest.param(
        """
        ---
        - name: Test play
          hosts: all
          tasks:
            - name: YAML folded block scalar with trailing newline
              ansible.builtin.add_host:
                name: >
                  {{ inventory_hostname }}
                groups: web
        """,
        id="yaml-folded-scalar",
    ),
    pytest.param(
        """
        ---
        - name: Test play
          hosts: all
          tasks:
            - name: YAML folded strip scalar
              ansible.builtin.add_host:
                name: >-
                  {{ inventory_hostname }}
                groups: web
        """,
        id="yaml-folded-strip-scalar",
    ),
    pytest.param(
        """
        ---
        - name: Test play
          hosts: all
          tasks:
            - name: YAML literal block scalar
              ansible.builtin.add_host:
                name: |
                  {{ inventory_hostname }}
                groups: web
        """,
        id="yaml-literal-scalar",
    ),
    pytest.param(
        """
        ---
        - name: Test play
          hosts: all
          tasks:
            - name: Official hostname alias
              ansible.builtin.add_host:
                hostname: "{{ inventory_hostname }}"
                groups: web
        """,
        id="hostname-alias",
    ),
    pytest.param(
        """
        ---
        - name: Test play
          hosts: all
          tasks:
            - name: Free-form key=value syntax
              ansible.builtin.add_host: name={{ inventory_hostname }} groups=web
        """,
        id="free-form-syntax",
    ),
    pytest.param(
        """
        ---
        - name: Test play
          hosts: all
          tasks:
            - name: Unrelated module should be ignored
              ansible.builtin.debug:
                msg: "add_host"
        """,
        id="unrelated-module",
    ),
]

INVALID_CASES = [
    pytest.param(
        """
        ---
        - name: Test play
          hosts: all
          tasks:
            - name: Hardcoded hostname with FQCN
              ansible.builtin.add_host:
                name: "web01.example.com"
                groups: web
        """,
        id="hardcoded-hostname-fqcn",
    ),
    pytest.param(
        """
        ---
        - name: Test play
          hosts: all
          tasks:
            - name: Hardcoded hostname with short name
              add_host:
                name: 10.0.0.5
                groups: dynamic
        """,
        id="hardcoded-ip-short-name",
    ),
    pytest.param(
        """
        ---
        - name: Test play
          hosts: all
          tasks:
            - name: Legacy namespace with dynamic variable
              ansible.legacy.add_host:
                name: "{{ item.ip }}"
                groups: dynamic
        """,
        id="legacy-namespace-other-var",
    ),
    pytest.param(
        """
        ---
        - name: Test play
          hosts: all
          tasks:
            - name: Composite string appending domain
              ansible.builtin.add_host:
                name: "{{ inventory_hostname }}.example.com"
                groups: web
        """,
        id="composite-string-suffix",
    ),
    pytest.param(
        """
        ---
        - name: Test play
          hosts: all
          tasks:
            - name: Jinja2 filter on inventory_hostname
              ansible.builtin.add_host:
                name: "{{ inventory_hostname | default('fallback') }}"
                groups: web
        """,
        id="jinja-filter-expression",
    ),
    pytest.param(
        """
        ---
        - name: Test play
          hosts: all
          tasks:
            - name: Official hostname alias with non-inventory value
              ansible.builtin.add_host:
                hostname: "{{ new_ec2_instance.public_ip }}"
                groups: dynamic
        """,
        id="hostname-alias-invalid",
    ),
    pytest.param(
        """
        ---
        - name: Test play
          hosts: all
          tasks:
            - name: Free-form syntax with hardcoded host
              ansible.builtin.add_host: name=192.168.1.50 groups=dynamic
        """,
        id="free-form-invalid",
    ),
    pytest.param(
        """
        ---
        - name: Test play
          hosts: all
          tasks:
            - name: Block scalar with extra text
              ansible.builtin.add_host:
                name: |
                  prefix-{{ inventory_hostname }}
                groups: web
        """,
        id="block-scalar-with-prefix",
    ),
    pytest.param(
        """
        ---
        - name: Test play
          hosts: all
          tasks:
            - name: Missing name and hostname parameters
              ansible.builtin.add_host:
                groups: web
        """,
        id="missing-name-parameter",
    ),
    pytest.param(
        """
        ---
        - name: Test play
          hosts: all
          tasks:
            - name: Non-string name value
              ansible.builtin.add_host:
                name: 12345
                groups: web
        """,
        id="non-string-name",
    ),
]


@pytest.mark.parametrize("playbook_yaml", VALID_CASES)
def test_valid_add_host_usage(
    tmp_path: Path,
    rules_collection: RulesCollection,
    playbook_yaml: str,
) -> None:
    """Valid uses of add_host (and unrelated tasks) should produce no matches."""
    matches = run_rule_on_yaml(tmp_path, rules_collection, playbook_yaml)
    assert len(matches) == 0


@pytest.mark.parametrize("playbook_yaml", INVALID_CASES)
def test_invalid_add_host_usage(
    tmp_path: Path,
    rules_collection: RulesCollection,
    playbook_yaml: str,
) -> None:
    """Invalid uses of add_host should trigger exactly one rule violation."""
    matches = run_rule_on_yaml(tmp_path, rules_collection, playbook_yaml)
    assert len(matches) == 1
    assert matches[0].rule.id == "no-dynamic-add-host"

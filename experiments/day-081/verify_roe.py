"""Hands-on check of Decepticon's RoE (Rules of Engagement) scope engine.

Imports decepticon_core.types.roe directly (installed from the cloned
BitterSecurity/Decepticon source, package `decepticon-core`, Apache-2.0)
and feeds it a few scenarios modeled on a typical isolated lab setup
(an operator scoping a 192.168.56.0/24 Metasploitable-style range), to
see whether the "fail-closed, operator-approved target only" design the
README advertises actually holds when the scope config is incomplete,
empty, or contains an accidental out-of-policy entry.

Run: python verify_roe.py
"""

from __future__ import annotations

from decepticon_core.types.roe import MachineEnforcement, evaluate_target

SEPARATOR = "-" * 70


def show(label: str, rules: MachineEnforcement, target: str) -> None:
    decision = evaluate_target(target, rules)
    print(f"{label}")
    print(f"  target={target!r} -> allow={decision.allow} reason={decision.reason_code}")
    print(f"  detail: {decision.reason_detail}")


def main() -> None:
    print(SEPARATOR)
    print("1) No RoE configured at all (operator forgot to set scope)")
    print(SEPARATOR)
    show("no rules object", MachineEnforcement(), "192.168.56.10")

    print(SEPARATOR)
    print("2) RoE configured with an EMPTY in_scope list")
    print(SEPARATOR)
    empty_scope = MachineEnforcement.from_dict({"in_scope": []})
    show("empty in_scope", empty_scope, "192.168.56.10")

    print(SEPARATOR)
    print("3) Operator scopes only the lab subnet (192.168.56.0/24)")
    print(SEPARATOR)
    lab_scope = MachineEnforcement.from_dict({"in_scope": ["192.168.56.0/24"]})
    show("in-scope host inside the lab subnet", lab_scope, "192.168.56.10")
    show("host just outside the lab subnet", lab_scope, "192.168.57.10")
    show("unrelated public IP", lab_scope, "8.8.8.8")

    print(SEPARATOR)
    print("4) Operator accidentally lists the cloud metadata IP as in-scope")
    print(SEPARATOR)
    careless_scope = MachineEnforcement.from_dict(
        {"in_scope": ["192.168.56.0/24", "169.254.169.254"]}
    )
    show("cloud metadata IP, even though explicitly in in_scope", careless_scope, "169.254.169.254")

    print(SEPARATOR)
    print("5) Operator scopes a wildcard that reaches a .gov lookalike host")
    print(SEPARATOR)
    tld_scope = MachineEnforcement.from_dict({"in_scope": ["*.example.gov"]})
    show("sensitive TLD host, default allow_sensitive_tlds=False", tld_scope, "test.example.gov")


if __name__ == "__main__":
    main()

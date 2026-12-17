from app.modules.detection.domain.rules.base import DetectionRule
from app.modules.detection.domain.rules.brute_force import BruteForceRule
from app.modules.detection.domain.rules.privilege_escalation import (
    PrivilegeEscalationRule,
)
from app.modules.detection.domain.rules.unusual_access import UnusualAccessRule

RULES: list[DetectionRule] = [
    PrivilegeEscalationRule(),
    BruteForceRule(),
    UnusualAccessRule(),
]


def test_rules_follow_the_detection_rule_contract():
    # mypy checks RULES: a rule with a wrong evaluate() would fail there
    assert [rule.name for rule in RULES] == [
        "privilege_escalation",
        "brute_force",
        "unusual_access",
    ]


def test_rule_names_are_unique():
    # The name goes to Alert.rule and is used to avoid duplicated alerts:
    # two rules with the same name would share their open alerts
    names = [rule.name for rule in RULES]

    assert len(names) == len(set(names))

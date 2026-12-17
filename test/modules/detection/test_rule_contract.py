from app.modules.detection.domain.rules.base import DetectionRule
from app.modules.detection.domain.rules.brute_force import BruteForceRule
from app.modules.detection.domain.rules.privilege_escalation import (
    PrivilegeEscalationRule,
)


def test_rules_follow_the_detection_rule_contract():
    # mypy checks this line: a rule with a wrong evaluate() would fail here
    rules: list[DetectionRule] = [PrivilegeEscalationRule(), BruteForceRule()]

    assert [rule.name for rule in rules] == ["privilege_escalation", "brute_force"]


def test_rule_names_are_unique():
    # The name goes to Alert.rule and is used to avoid duplicated alerts:
    # two rules with the same name would share their open alerts
    rules: list[DetectionRule] = [PrivilegeEscalationRule(), BruteForceRule()]
    names = [rule.name for rule in rules]

    assert len(names) == len(set(names))

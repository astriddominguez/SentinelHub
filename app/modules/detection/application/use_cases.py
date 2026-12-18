from loguru import logger

from app.modules.alert.application.interfaces import IAlertRepository
from app.modules.alert.domain.entities import Alert
from app.modules.detection.application.exceptions import DetectionException
from app.modules.detection.application.interfaces import (
    IEventCounter,
    IUsualCountryStore,
)
from app.modules.detection.domain.rules.base import DetectionRule
from app.modules.detection.domain.rules.brute_force import (
    WINDOW_SECONDS,
    BruteForceRule,
)
from app.modules.detection.domain.value_objects import Detection, DetectionContext
from app.modules.events.domain.entities import Event
from app.modules.events.domain.enums import EventType
from app.modules.shared.application.exceptions import DomainException, StandardException
from app.modules.shared.domain.entities import DomainError


class EvaluateEvent:
    """
    Runs the detection rules on an event and creates the alerts they raise,
    without duplicates.

    The rules are received, not created here: adding a rule means adding it to
    the list, without changing this class (open/closed principle).
    """

    def __init__(
        self,
        rules: list[DetectionRule],
        event_counter: IEventCounter,
        usual_country_store: IUsualCountryStore,
        alert_repository: IAlertRepository,
    ) -> None:
        self.rules = rules
        self.event_counter = event_counter
        self.usual_country_store = usual_country_store
        self.alert_repository = alert_repository

    async def evaluate(self, event: Event) -> list[Alert]:
        """Evaluate the event and return the alerts created (maybe none)."""
        # This runs in the background, after the API has answered: if it fails,
        # the log is the only place where the error can be seen. Only the event
        # id is logged, not the user (personal data).
        try:
            logger.debug(f"Evaluating event {event.id} of type '{event.type.value}'.")

            context = await self._build_context(event)
            detections = self._run_rules(context)

            created: list[Alert] = []
            for detection in detections:
                # While an alert of this rule is open for this subject, the same
                # attack (6th, 7th... failed login) must not create another one.
                open_alert = await self.alert_repository.get_open_by_rule_and_subject(
                    detection.rule, detection.subject
                )
                if open_alert is not None:
                    logger.debug(
                        f"Rule '{detection.rule}' fired for event {event.id}, but "
                        f"alert {open_alert.id} is still open: no new alert."
                    )
                    continue

                alert = Alert(
                    rule=detection.rule,
                    severity=detection.severity,
                    subject=detection.subject,
                    event_ids=list(detection.event_ids),
                )
                created.append(await self.alert_repository.create(alert))

            await self._remember_usual_country(event, context)

            logger.debug(
                f"Event {event.id} evaluated: {len(created)} alert(s) created."
            )
            return created
        except StandardException:
            raise
        except DomainError as e:
            raise DomainException(e)
        except Exception as e:
            logger.opt(exception=e).error(
                f"An unexpected error occurred while evaluating event {event.id}."
            )
            raise DetectionException()

    def _run_rules(self, context: DetectionContext) -> list[Detection]:
        detections: list[Detection] = []
        for rule in self.rules:
            # A broken rule must not stop the others: a real privilege escalation
            # would be lost because of a bug in another rule. Errors of the
            # counter or the repositories are not caught here: without them no
            # rule can work, so the whole evaluation fails.
            try:
                detection = rule.evaluate(context)
            except Exception as e:
                logger.opt(exception=e).error(
                    f"Rule '{rule.name}' failed evaluating event {context.event.id}."
                )
                continue

            if detection is not None:
                detections.append(detection)
        return detections

    async def _build_context(self, event: Event) -> DetectionContext:
        # Only the data the event can use: a file_access must not add to the
        # failed login counter.
        failed_login_count = 0
        if event.type == EventType.LOGIN_FAILED:
            failed_login_count = await self.event_counter.increment(
                f"{BruteForceRule.name}:{event.user}", WINDOW_SECONDS
            )

        usual_country = None
        if event.type == EventType.LOGIN_SUCCESS:
            usual_country = await self.usual_country_store.get(event.user)

        return DetectionContext(
            event=event,
            failed_login_count=failed_login_count,
            usual_country=usual_country,
        )

    async def _remember_usual_country(
        self, event: Event, context: DetectionContext
    ) -> None:
        # The usual country is the country of the first successful login: it is
        # only stored while none is known, so later logins are compared with it.
        if event.type != EventType.LOGIN_SUCCESS:
            return

        if event.country is None:
            return

        if context.usual_country is not None:
            return

        await self.usual_country_store.set(event.user, event.country)

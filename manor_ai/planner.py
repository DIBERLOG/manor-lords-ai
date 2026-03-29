from __future__ import annotations

from manor_ai.config import Thresholds
from manor_ai.state import ActionType, GameState, PlannedAction, ProblemReport


class RulePlanner:
    def __init__(self, thresholds: Thresholds) -> None:
        self._thresholds = thresholds

    def choose_action_for_alerts(self, alerts: list[str]) -> PlannedAction | None:
        joined = " | ".join(alerts).lower()
        if not joined:
            return None
        if any(token in joined for token in ["homeless", "bездом", "unhoused", "housing"]):
            return PlannedAction(ActionType.BUILD_BURGAGE_PLOT, "alert-driven: homelessness/housing issue")
        if any(token in joined for token in ["firewood", "fuel", "дров", "топлив"]):
            return PlannedAction(ActionType.BUILD_WOODCUTTER, "alert-driven: fuel shortage")
        if any(token in joined for token in ["food", "hunger", "starv", "голод", "еда"]):
            return PlannedAction(ActionType.BUILD_HUNTING_CAMP, "alert-driven: food shortage")
        if any(token in joined for token in ["timber", "wood", "бревн", "лес"]):
            return PlannedAction(ActionType.BUILD_LOGGING_CAMP, "alert-driven: timber shortage")
        return None

    def build_problem_reports(self, state: GameState) -> list[ProblemReport]:
        reports: list[ProblemReport] = []
        for alert in state.alerts:
            lowered = alert.lower()
            problem_type = "red_alert"
            recommendation = "Inspect the alert and stabilize the related resource chain."
            if any(token in lowered for token in ["homeless", "bездом", "unhoused", "housing"]):
                problem_type = "homelessness_alert"
                recommendation = "Add burgage plots or free housing quickly."
            elif any(token in lowered for token in ["food", "hunger", "starv", "голод", "еда"]):
                problem_type = "food_alert"
                recommendation = "Increase food production before settlement stability drops."
            elif any(token in lowered for token in ["firewood", "fuel", "дров", "топлив"]):
                problem_type = "fuel_alert"
                recommendation = "Increase firewood production or secure timber input."
            reports.append(
                ProblemReport(
                    problem_type=problem_type,
                    severity="high",
                    recommendation=recommendation,
                    summary=alert,
                )
            )
        if state.confidence < 0.35:
            reports.append(
                ProblemReport(
                    problem_type="ocr_confidence",
                    severity="high",
                    recommendation="Recalibrate HUD zones or keep the game HUD fully visible.",
                    summary="low OCR confidence",
                )
            )
        if state.food < self._thresholds.food_min:
            reports.append(
                ProblemReport(
                    problem_type="food_shortage",
                    severity="high" if state.food <= max(4, self._thresholds.food_min // 2) else "medium",
                    recommendation="Increase food income. Consider a hunting camp or another food source.",
                    summary=f"food shortage ({state.food})",
                )
            )
        if state.firewood < self._thresholds.firewood_min:
            reports.append(
                ProblemReport(
                    problem_type="firewood_shortage",
                    severity="high" if state.firewood <= max(3, self._thresholds.firewood_min // 2) else "medium",
                    recommendation="Increase fuel production. Consider a woodcutter near timber supply.",
                    summary=f"firewood shortage ({state.firewood})",
                )
            )
        if state.timber <= self._thresholds.timber_min:
            reports.append(
                ProblemReport(
                    problem_type="timber_shortage",
                    severity="high" if state.timber <= max(3, self._thresholds.timber_min // 2) else "medium",
                    recommendation="Increase timber production. Consider another logging camp.",
                    summary=f"timber shortage ({state.timber})",
                )
            )
        if state.housing_free < self._thresholds.housing_free_min:
            reports.append(
                ProblemReport(
                    problem_type="housing_shortage",
                    severity="medium" if state.housing_free > 0 else "high",
                    recommendation="Add burgage plots before settlement growth stalls.",
                    summary=f"housing shortage ({state.housing_free})",
                )
            )
        if not reports:
            reports.append(
                ProblemReport(
                    problem_type="none",
                    severity="low",
                    recommendation="No urgent intervention needed. Maintain stability and monitor resources.",
                    summary="no major problems",
                )
            )
        return reports

    def detect_problems(self, state: GameState) -> list[str]:
        return [report.summary for report in self.build_problem_reports(state) if report.problem_type != "none"]

    def choose_action(self, state: GameState) -> PlannedAction:
        if state.confidence < 0.35:
            return PlannedAction.none("state confidence too low")

        if state.timber <= self._thresholds.timber_min:
            return PlannedAction(
                action_type=ActionType.BUILD_LOGGING_CAMP,
                reason=f"timber low: {state.timber}",
            )

        if state.firewood < self._thresholds.firewood_min:
            return PlannedAction(
                action_type=ActionType.BUILD_WOODCUTTER,
                reason=f"firewood low: {state.firewood}",
            )

        if state.food < self._thresholds.food_min:
            return PlannedAction(
                action_type=ActionType.BUILD_HUNTING_CAMP,
                reason=f"food low: {state.food}",
            )

        if state.housing_free < self._thresholds.housing_free_min:
            return PlannedAction(
                action_type=ActionType.BUILD_BURGAGE_PLOT,
                reason=f"housing low: {state.housing_free}",
            )

        return PlannedAction.none()

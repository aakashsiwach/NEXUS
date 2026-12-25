import unittest

from planning import RuleBasedPlanner, build_plan


class PlanningTests(unittest.TestCase):
    def test_rule_based_plan_has_ordered_dependencies(self):
        plan = build_plan(
            "Compare retrieval methods. Evaluate latency and answer quality.",
            "Public technical sources only",
            max_tasks=12,
        )
        self.assertEqual(plan["provider"], "rule_based")
        self.assertGreaterEqual(len(plan["tasks"]), 5)
        research_tasks = [task for task in plan["tasks"] if task["title"].startswith("Research:")]
        self.assertEqual(len(research_tasks), 2)
        for index, task in enumerate(plan["tasks"]):
            self.assertTrue(task["title"])
            self.assertTrue(all(0 <= dep < index for dep in task["depends_on"]))

    def test_planner_respects_task_limit(self):
        plan = build_plan("Research a bounded topic", "Public sources", max_tasks=2)
        self.assertEqual(len(plan["tasks"]), 2)

    def test_empty_objective_and_invalid_limit_are_rejected(self):
        with self.assertRaises(ValueError):
            build_plan(" ", "Public sources")
        with self.assertRaises(ValueError):
            build_plan("Topic", "Public sources", max_tasks=21)

    def test_provider_contract_can_be_replaced(self):
        class StubPlanner:
            name = "stub"

            def generate(self, objective, scope, max_tasks):
                return [{"title": "Stub task", "priority": 1, "depends_on": []}]

        plan = build_plan("Topic", "Scope", provider=StubPlanner())
        self.assertEqual(plan["provider"], "stub")
        self.assertEqual(plan["tasks"][0]["title"], "Stub task")

    def test_forward_dependency_is_rejected(self):
        class InvalidPlanner:
            name = "invalid"

            def generate(self, objective, scope, max_tasks):
                return [
                    {"title": "First", "priority": 1, "depends_on": [1]},
                    {"title": "Second", "priority": 1, "depends_on": []},
                ]

        with self.assertRaises(ValueError):
            build_plan("Topic", "Scope", provider=InvalidPlanner())


if __name__ == "__main__":
    unittest.main()

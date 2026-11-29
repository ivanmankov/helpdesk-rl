"""Boundary checks for the SLA, transfers and observation bins."""

import unittest

from helpdesk import (
    DECISION, ROUTINE, SHIFT, SLA, URGENT, Demand, Desk, age_bin, size_bin,
)


class DeskTests(unittest.TestCase):
    def test_deadline_is_inclusive_and_breach_is_charged_once(self):
        desk = Desk([Demand(URGENT, 0, SLA[URGENT]), Demand(URGENT, 0, 2)])
        rewards = []
        while desk.clock < SHIFT:
            rewards.append(desk.step(ROUTINE))
        exact, late = desk.tickets
        self.assertEqual(exact.completed, exact.deadline)
        self.assertFalse(exact.breached)
        self.assertTrue(late.breached)
        self.assertEqual(late.completed, late.deadline + 2)
        self.assertEqual(desk.metrics()["urgent_breached"], 1)
        self.assertAlmostEqual(-sum(rewards), 3 + 12 * 0.03)

    def test_transfer_finishes_busy_ticket_then_consumes_two_ticks(self):
        desk = Desk([
            Demand(ROUTINE, DECISION - 1, 6),
            Demand(ROUTINE, DECISION - 1, 4),
        ])
        desk.step(ROUTINE)
        self.assertIs(desk.flex.ticket, desk.tickets[1])
        desk.step(URGENT)
        self.assertEqual(desk.tickets[1].completed, DECISION - 1 + 4)
        self.assertEqual(desk.switches, 1)
        self.assertEqual(desk.transfer_ticks, 2)
        self.assertEqual(desk.home, URGENT)
        self.assertIsNone(desk.target)
        self.assertIsNone(desk.flex.ticket)

    def test_late_arrivals_count_in_backlog_without_counting_as_breaches(self):
        desk = Desk([Demand(ROUTINE, SHIFT - 1, 4)] * 3)
        while desk.clock < SHIFT:
            desk.step(ROUTINE)
        metrics = desk.metrics()
        self.assertEqual(metrics["routine_eligible"], 0)
        self.assertEqual(metrics["routine_breached"], 0)
        self.assertEqual(metrics["routine_open"], 3)
        self.assertEqual(metrics["routine_wait_minutes"], 5)
        self.assertAlmostEqual(metrics["cost"], 3 * 0.75 + 0.03)

    def test_open_ticket_due_at_closing_counts_twice_in_distinct_metrics(self):
        desk = Desk([Demand(URGENT, SHIFT - SLA[URGENT], SLA[URGENT] + 1)])
        while desk.clock < SHIFT:
            desk.step(ROUTINE)
        metrics = desk.metrics()
        self.assertEqual(metrics["urgent_eligible"], 1)
        self.assertEqual(metrics["urgent_breached"], 1)
        self.assertEqual(metrics["urgent_open"], 1)
        self.assertAlmostEqual(metrics["cost"], 3.75)

    def test_bin_boundaries(self):
        self.assertEqual([size_bin(n) for n in (0, 1, 2, 3, 5, 6)], [0, 1, 1, 2, 2, 3])
        for sla in SLA:
            self.assertEqual(
                [age_bin(n, sla) for n in (None, 0, sla // 2 - 1, sla // 2, sla - 1, sla)],
                [0, 1, 1, 2, 2, 3],
            )


if __name__ == "__main__":
    unittest.main()

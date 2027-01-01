import unittest
from unittest.mock import Mock

from phase_three.agent import CrisisAgent


class NatablaanChatRoutingTest(unittest.TestCase):
    def test_known_question_uses_structured_decision_before_general_retrieval(self):
        agent = object.__new__(CrisisAgent)
        agent.use_triage = True
        agent._react_loop = Mock(side_effect=AssertionError("general retrieval must not run"))

        response = agent.run(
            "Was Sta. Lucia\u2013Salcedo Road in Natablaan passable at SitRep #29's as-of time?"
        )

        self.assertEqual(response.intent, "GENERAL")
        self.assertIn("Pending", response.answer)
        self.assertIn("cannot distinguish the matching rows", response.answer)
        self.assertIn("NPATV", response.answer)
        self.assertIn("PATV", response.answer)
        self.assertIn("PDF page 121", response.answer)
        self.assertIn("No citation is attached", response.answer)
        self.assertEqual(response.sources, [])
        self.assertEqual(response.iterations, 0)
        agent._react_loop.assert_not_called()

    def test_other_questions_keep_the_general_agent_path(self):
        agent = object.__new__(CrisisAgent)
        agent.use_triage = False
        agent._react_loop = Mock(return_value=("normal path", [], 2))

        response = agent.run("How should I prepare a family emergency kit?")

        self.assertEqual(response.answer, "normal path")
        agent._react_loop.assert_called_once()


if __name__ == "__main__":
    unittest.main()

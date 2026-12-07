import os
import runpy
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch


class ModelSelectionTests(unittest.TestCase):
    def test_model_sent_to_chat_completions(self):
        graph_file = Path(__file__).resolve().parents[1] / "src" / "graph.py"
        message = SimpleNamespace(content="Hello.")
        create = Mock(return_value=SimpleNamespace(choices=[SimpleNamespace(message=message)]))
        client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
        modules = {
            "openai": SimpleNamespace(OpenAI=lambda **kwargs: client),
            "langgraph.graph": SimpleNamespace(StateGraph=object, END=object()),
        }
        with patch.dict(sys.modules, modules):
            agent_type = runpy.run_path(str(graph_file))["Agent"]
        cases = [(None, "gpt-4o"), ("  ", "gpt-4o"), (" other-model ", "other-model")]
        for configured, expected in cases:
            with self.subTest(configured=configured):
                create.reset_mock()
                env = {} if configured is None else {"OPENAI_MODEL": configured}
                with patch.dict(os.environ, env, clear=True):
                    self.assertEqual(agent_type().run("Hi"), "Hello.")
                create.assert_called_once()
                self.assertEqual(create.call_args.kwargs["model"], expected)

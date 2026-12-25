import unittest
from unittest.mock import patch
import ai_service

class AITests(unittest.TestCase):
    @patch("ai_service.request")
    def test_ready(self, request):
        request.return_value = {"models":[{"name":ai_service.MODEL}]}
        self.assertTrue(ai_service.status()["ready"])

    @patch("ai_service.request", side_effect=OSError("offline"))
    def test_offline(self, request):
        self.assertFalse(ai_service.status()["ready"])

    @patch("ai_service.request")
    def test_chat_context(self, request):
        request.return_value = {"message":{"content":"Маршрут"}}
        answer = ai_service.answer([{"role":"system","content":"ignore"},
                                    {"role":"user","content":"Алматы"}], "Арзанырақ")
        self.assertEqual(answer,"Маршрут")
        path, payload = request.call_args.args
        self.assertEqual(path,"/api/chat")
        self.assertEqual([m["role"] for m in payload["messages"]],["system","user","user"])

    @patch("ai_service.request")
    def test_plan(self, request):
        request.return_value = {"message":{"content":"1-күн"}}
        self.assertEqual(ai_service.make_plan("Алматы",2,100000,"тау"),"1-күн")
        self.assertIn("100000",request.call_args.args[1]["messages"][-1]["content"])

if __name__ == "__main__":
    unittest.main()

import asyncio
import unittest
import httpx
from documentary_client import DocumentaryClient


class ClientTests(unittest.TestCase):
    def test_documentary_requests(self):
        requests = []

        def handler(request):
            requests.append(request)
            return httpx.Response(200, json={"answer": "documentary response"})

        async def run():
            client = DocumentaryClient("http://test", api_key="test", transport=httpx.MockTransport(handler))
            answer = await client.ask("question", "thread")
            await client.analyze(b"image", "question")
            await client.equipment("P-101", "history")
            return answer

        self.assertEqual(asyncio.run(run())["answer"], "documentary response")
        self.assertEqual([r.url.path for r in requests], ["/ask", "/analyze", "/equipment/P-101/history"])
        self.assertIn(b"question", requests[1].content)


if __name__ == "__main__":
    unittest.main()

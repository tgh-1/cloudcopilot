import unittest
from unittest.mock import patch

import httpx
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    RateLimitError,
)

from app import ERROR_MESSAGES, app


class AnalyzeErrorHandlingTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()
        self.payload = {"messages": [{"role": "user", "content": "个人博客"}]}
        self.request = httpx.Request("POST", "https://example.com/v1/responses")

    def post_with_error(self, error):
        with patch("app.analyze_conversation", side_effect=error):
            return self.client.post("/api/analyze", json=self.payload)

    def status_error(self, error_type, status_code):
        response = httpx.Response(status_code, request=self.request)
        return error_type("provider detail containing a secret", response=response, body=None)

    def test_authentication_error_is_safe_and_actionable(self):
        response = self.post_with_error(self.status_error(AuthenticationError, 401))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.get_json()["error"], ERROR_MESSAGES["authentication"])
        self.assertNotIn("secret", response.get_data(as_text=True))

    def test_rate_limit_error_has_retryable_status(self):
        response = self.post_with_error(self.status_error(RateLimitError, 429))
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.get_json()["error"], ERROR_MESSAGES["rate_limit"])

    def test_timeout_and_connection_errors_are_distinguished(self):
        errors = [
            APITimeoutError(self.request),
            APIConnectionError(request=self.request),
        ]
        for error in errors:
            with self.subTest(error=type(error).__name__):
                response = self.post_with_error(error)
                self.assertEqual(response.status_code, 503)
                self.assertEqual(response.get_json()["error"], ERROR_MESSAGES["connection"])

    def test_other_upstream_status_is_not_exposed(self):
        response = self.post_with_error(self.status_error(APIStatusError, 500))
        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.get_json()["error"], ERROR_MESSAGES["upstream"])
        self.assertNotIn("secret", response.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()

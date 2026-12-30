import unittest
from unittest.mock import patch

import requests

from tap_impact.client import (
    ImpactBadRequestError,
    ImpactClient,
    ImpactError,
    ImpactForbiddenError,
    ImpactNotFoundError,
    ImpactUnauthorizedError,
    raise_for_error,
)


def make_response(status_code, body):
    response = requests.Response()
    response.status_code = status_code
    response.reason = 'Test error'
    response.url = 'https://api.impact.com/test'
    response._content = body
    return response


class TestClientErrors(unittest.TestCase):
    def test_forbidden_response_bodies(self):
        bodies = [
            b'',
            b'<html>Forbidden</html>',
            b'{}',
            b'[]',
            b'null',
            b'"Forbidden"',
            b'{"message": "Forbidden"}',
            b'{"error": "Forbidden", "message": "No access"}',
            b'{"errorCode": "Forbidden", "status": 400}',
            b'{"error": "Forbidden", "status": "403"}',
        ]
        for body in bodies:
            with self.subTest(body=body):
                with self.assertRaises(ImpactForbiddenError):
                    raise_for_error(make_response(403, body))

    def test_preserves_api_error_message(self):
        response = make_response(
            403, b'{"error": "Forbidden", "message": "No access", "status": 403}')
        with self.assertRaisesRegex(ImpactForbiddenError, 'Forbidden: No access'):
            raise_for_error(response)

    def test_other_http_errors_use_http_status(self):
        cases = [
            (400, ImpactBadRequestError),
            (401, ImpactUnauthorizedError),
            (404, ImpactNotFoundError),
            (418, ImpactError),
        ]
        for status_code, exception in cases:
            with self.subTest(status_code=status_code):
                with self.assertRaises(exception):
                    raise_for_error(make_response(status_code, b''))

    def test_success_does_not_raise(self):
        raise_for_error(make_response(200, b'{}'))

    def test_get_raises_forbidden_before_parsing_empty_body(self):
        client = ImpactClient('account', 'token', 'Advertisers')
        with patch.object(client, 'check_access', return_value=True), \
                patch.object(requests.Session, 'request',
                             return_value=make_response(403, b'')):
            with client:
                with self.assertRaises(ImpactForbiddenError):
                    client.get('Campaigns')

import hashlib
import json
import os
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pymupdf
import requests
from streamlit.testing.v1 import AppTest

from app import (
    extract_invoice_details,
    extract_pdf_text,
    make_email_draft,
    send_email_via_power_automate,
)


def client_returning(content):
    message = SimpleNamespace(content=content)
    choice = SimpleNamespace(message=message)
    response = SimpleNamespace(choices=[choice])
    return SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(create=Mock(return_value=response))
        )
    )


class InvoiceAppTests(unittest.TestCase):
    def test_approved_email_renders_dollar_rain(self):
        invoice_path = Path(__file__).resolve().parents[1] / "INV-2002.pdf"
        invoice_bytes = invoice_path.read_bytes()
        file_id = hashlib.sha256(invoice_bytes).hexdigest()[:16]
        details = {
            "company_name": "Acme Ltd",
            "invoice_number": "INV-42",
            "date": "2026-01-02",
            "amount": "100.00 USD",
            "tax": "10.00 USD",
        }

        with patch.dict(
            os.environ,
            {"GROQ_API_KEY": "test-key", "PA_WEBHOOK_URL": "https://example.test/flow"},
        ), patch("requests.post") as post:
            response = Mock()
            post.return_value = response
            test_app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"))
            test_app.run()
            app_markup = "\n".join(element.value for element in test_app.markdown)
            self.assertIn("A CLEARER INVOICE WORKFLOW", app_markup)
            self.assertIn("Invoices in.", app_markup)
            self.assertNotIn("YOUR LOCAL INVOICE WORKSPACE", app_markup)
            self.assertNotIn("http://localhost", app_markup)
            test_app.file_uploader[0].set_value(
                ("INV-2002.pdf", invoice_bytes, "application/pdf")
            )
            test_app.session_state["invoices"] = {
                file_id: {"details": details, "draft": make_email_draft(details)}
            }
            test_app.run()
            test_app.checkbox[0].check()
            test_app.button[1].click().run()

        self.assertFalse(test_app.exception)
        self.assertTrue(post.called)
        rain_markup = [
            element.value
            for element in test_app.markdown
            if '<div class="invoice-dollar-rain"' in element.value
        ]
        self.assertEqual(len(rain_markup), 1)
        self.assertEqual(rain_markup[0].count('class="invoice-dollar"'), 22)

    def test_extracts_all_required_fields(self):
        expected = {
            "company_name": "Acme Ltd",
            "invoice_number": "INV-42",
            "date": "2026-01-02",
            "amount": "100.00 USD",
            "tax": "10.00 USD",
        }
        client = client_returning(json.dumps(expected))

        self.assertEqual(extract_invoice_details(client, "test-model", "invoice text"), expected)

    def test_rejects_response_missing_a_field(self):
        client = client_returning(json.dumps({"company_name": "Acme Ltd"}))

        with self.assertRaisesRegex(ValueError, "missing"):
            extract_invoice_details(client, "test-model", "invoice text")

    def test_rejects_pdf_without_selectable_text(self):
        document = pymupdf.open()
        document.new_page()

        with self.assertRaisesRegex(ValueError, "no selectable text"):
            extract_pdf_text(document.tobytes())

        document.close()

    def test_email_draft_returns_subject_and_body(self):
        details = {
            "company_name": "Acme Ltd",
            "invoice_number": "INV-42",
            "date": "2026-01-02",
            "amount": "100.00 USD",
            "tax": "10.00 USD",
        }

        draft = make_email_draft(details)

        self.assertEqual(set(draft), {"subject", "body"})
        self.assertIn("Invoice spotlight: Acme Ltd", draft["subject"])
        self.assertIn("INV-42", draft["subject"])
        self.assertIn("NORTHSTAR", draft["body"])
        self.assertIn("INVOICE DESK", draft["body"])
        self.assertIn("INVOICE SUMMARY", draft["body"])
        self.assertIn("Invoice number</td>", draft["body"])
        self.assertIn("INV-42</td>", draft["body"])
        self.assertIn("100.00 USD</td>", draft["body"])
        self.assertIn("10.00 USD</td>", draft["body"])

    def test_email_html_escapes_invoice_values(self):
        details = {
            "company_name": "<img src=x onerror=alert(1)>",
            "invoice_number": "INV-<42>",
            "date": "",
            "amount": "",
            "tax": "",
        }

        draft = make_email_draft(details)

        self.assertIn("&lt;img src=x onerror=alert(1)&gt;", draft["body"])
        self.assertNotIn("<img src=x", draft["body"])
        self.assertIn("Not provided", draft["body"])

    def test_posts_power_automate_payload(self):
        response = Mock()
        with unittest.mock.patch("app.requests.post", return_value=response) as post:
            send_email_via_power_automate("https://example.test/flow", "Subject", "Body")

        post.assert_called_once_with(
            "https://example.test/flow",
            json={"subject": "Subject", "body": "Body"},
            timeout=30,
        )
        response.raise_for_status.assert_called_once_with()

    def test_reports_failed_power_automate_response(self):
        response = Mock()
        response.raise_for_status.side_effect = requests.HTTPError("bad response")
        with unittest.mock.patch("app.requests.post", return_value=response):
            with self.assertRaises(requests.HTTPError):
                send_email_via_power_automate("https://example.test/flow", "Subject", "Body")

    def test_requires_power_automate_webhook(self):
        with self.assertRaisesRegex(ValueError, "PA_WEBHOOK_URL"):
            send_email_via_power_automate("", "Subject", "Body")


if __name__ == "__main__":
    unittest.main()

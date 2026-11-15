import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

import pymupdf

from app import extract_invoice_details, extract_pdf_text, make_email_draft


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

    def test_email_draft_includes_reviewed_details_and_recipient(self):
        details = {
            "company_name": "Acme Ltd",
            "invoice_number": "INV-42",
            "date": "2026-01-02",
            "amount": "100.00 USD",
            "tax": "10.00 USD",
        }

        draft = make_email_draft(details, "review@example.com")

        self.assertIn("To: review@example.com", draft)
        self.assertIn("Invoice number: INV-42", draft)
        self.assertIn("Amount: 100.00 USD", draft)
        self.assertIn("Tax: 10.00 USD", draft)


if __name__ == "__main__":
    unittest.main()

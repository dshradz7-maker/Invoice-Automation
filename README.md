# Invoice review

A small Streamlit app that extracts invoice details with Groq and submits an
email to a Power Automate flow only after the user reviews and approves it.

## Run locally

1. Install the dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

2. Set `GROQ_API_KEY` and `PA_WEBHOOK_URL` in the existing `.env` file.
   Optionally set `GROQ_MODEL` to a Groq chat model that supports JSON mode.
   The default is `llama-3.3-70b-versatile`.
3. Start the app:

   ```powershell
   streamlit run app.py --server.port 8765
   ```

Upload one or more text-based PDF invoices, extract and edit the details, and
create the email. Review and edit the catchy subject and styled HTML body
(including the fictional Northstar Invoice Desk wordmark) in the preview. Check
the approval box, then select **Approve and send email** to post
`{"subject": "...", "body": "..."}` to the Power Automate webhook. The flow is
responsible for email delivery. If a webhook request fails or times out, check
the flow's run history before retrying because it may already have accepted the
request. Amounts and dates are preserved as found in the invoice.
Scanned/image-only or encrypted PDFs are not supported.

The app uses a blue editorial-style header and invoice illustration. A short
dollar-rain animation plays after Power Automate confirms a user-approved
email request.

Run the focused tests with `python -m unittest discover -s tests`.

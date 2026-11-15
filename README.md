# Invoice review

A small Streamlit app that extracts invoice details with Groq and prepares an
email draft for human review. It does not send email.

## Run locally

1. Install the dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

2. Set `GROQ_API_KEY` in the existing `.env` file. Optionally set `GROQ_MODEL`
   to a Groq chat model that supports JSON mode. The default is
   `llama-3.3-70b-versatile`.
3. Start the app:

   ```powershell
   streamlit run app.py
   ```

Upload one or more text-based PDF invoices, extract their details, review and
edit the fields, then create a copyable email draft. Amounts and dates are
preserved as found in the invoice. Scanned/image-only or encrypted PDFs are not
supported.

Run the focused tests with `python -m unittest discover -s tests`.

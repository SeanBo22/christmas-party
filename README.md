# Christmas Party RSVP

A Streamlit RSVP page for the Christmas party. RSVPs go to the Google Sheet tab
`christmas`. Without credentials, the app saves them to a local CSV file instead.

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Google Sheets setup

1. In Google Cloud Console, create or choose a project. Enable the **Google Sheets API**
   and the **Google Drive API**.
2. Go to IAM & Admin → Service Accounts. Create a service account and make sure it is enabled.
   Open it, then go to Keys → Add key → Create new key → JSON.
3. In the `christmas` Google Sheet, click **Share** and add the service account's
   `client_email` as an **Editor**.
4. In row 1 of the `christmas` tab, put these headers: `name`, `rsvp`, `bringing`.
5. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and fill it in
   from the JSON key. Set `spreadsheet` to the sheet's URL.

## Deploy

1. Push to GitHub. `.streamlit/config.toml` (the theme) is committed, but `.streamlit/secrets.toml` is not.
2. On https://share.streamlit.io, click **Create app**. Pick this repo and use `app.py` as the main file.
3. Under **Advanced settings**:
   - Set **Python version** to **3.12**.
   - Paste the whole contents of your local `.streamlit/secrets.toml` into **Secrets**.
4. Click **Deploy**.

To change the secrets later, go to the app's **Settings → Secrets**. To change the Python version,
delete the app and deploy it again.

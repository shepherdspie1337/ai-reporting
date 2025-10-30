# Reporting Tool

This is a Flask-based web application for generating monthly performance reports for advertising clients.

## Setup

1.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

2.  **Create a `.env` file:**
    Create a `.env` file in the `reporting_tool` directory and add the following environment variables:
    ```
    SECRET_KEY='your_flask_secret_key'
    GEMINI_API_KEY='your_gemini_api_key'
    GOOGLE_ADS_DEVELOPER_TOKEN='your_google_ads_developer_token'
    GOOGLE_ADS_LOGIN_CUSTOMER_ID='your_google_ads_login_customer_id'
    ```

3.  **Create `credentials.json`:**
    Follow these steps to create your `credentials.json` file:
    1.  Go to the [Google Cloud Console](https://console.cloud.google.com/).
    2.  Create a new project (or select an existing one).
    3.  Enable the **Google Analytics Data API** and the **Google Ads API**.
    4.  Create an **OAuth 2.0 Client ID**:
        *   Go to "APIs & Services" > "Credentials".
        *   Click "Create Credentials" > "OAuth client ID".
        *   Select "Web application".
        *   Add `http://127.0.0.1:5000` to the "Authorized JavaScript origins".
        *   Add `http://127.0.0.1:5000/oauth2callback` to the "Authorized redirect URIs".
        *   Click "Create".
    5.  Download the credentials and rename the file to `credentials.json`.
    6.  Place the `credentials.json` file in the `reporting_tool` directory.

4.  **Run the application:**
    ```bash
    python app.py
    ```

from flask import Flask, render_template, redirect, url_for, flash, session, request
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, ValidationError
from werkzeug.security import generate_password_hash, check_password_hash
import os
from dotenv import load_dotenv
import google.oauth2.credentials
import google_auth_oauthlib.flow
from googleapiclient.discovery import build
import google.generativeai as genai
from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///db.sqlite'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

genai.configure(api_key=os.getenv('GEMINI_API_KEY'))

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# ... (rest of the models and forms are the same)

@app.route('/generate_report/<int:client_id>')
@login_required
def generate_report(client_id):
    client = Client.query.get_or_404(client_id)
    user_creds_model = current_user.credentials
    if not user_creds_model:
        return "User has no credentials."

    creds_dict = {
        'token': user_creds_model.token,
        'refresh_token': user_creds_model.refresh_token,
        'token_uri': user_creds_model.token_uri,
        'client_id': user_creds_model.client_id,
        'client_secret': user_creds_model.client_secret,
        'scopes': user_creds_model.scopes.split(' ')
    }

    credentials = google.oauth2.credentials.Credentials(**creds_dict)

    try:
        # Fetch GA4 Data
        analytics = build('analyticsdata', 'v1beta', credentials=credentials)
        request_body = {
            'requests': [
                {
                    'dateRanges': [{'startDate': '28daysAgo', 'endDate': 'yesterday'}],
                    'dimensions': [{'name': 'date'}],
                    'metrics': [{'name': 'activeUsers'}]
                }
            ]
        }
        analytics_data = analytics.properties().batchRunReports(property='properties/' + client.ga4_property_id, body=request_body).execute()

        # Fetch Google Ads Data
        googleads_client = GoogleAdsClient.load_from_dict({
            "developer_token": "YOUR_DEVELOPER_TOKEN", # TODO: Move to .env
            "client_id": creds_dict['client_id'],
            "client_secret": creds_dict['client_secret'],
            "refresh_token": creds_dict['refresh_token'],
            "login_customer_id": "YOUR_LOGIN_CUSTOMER_ID" # TODO: Move to .env
        })

        ga_service = googleads_client.get_service("GoogleAdsService")
        query = """
            SELECT
                campaign.name,
                metrics.impressions,
                metrics.clicks,
                metrics.cost_micros
            FROM campaign
            WHERE
                campaign.status = 'ENABLED'
            ORDER BY
                metrics.impressions DESC
            LIMIT 10
        """

        search_request = googleads_client.get_type("SearchGoogleAdsStreamRequest")
        search_request.customer_id = client.google_ads_id
        search_request.query = query
        stream = ga_service.search_stream(search_request)
        ads_data = []
        for batch in stream:
            for row in batch.results:
                ads_data.append({
                    "campaign": row.campaign.name,
                    "impressions": row.metrics.impressions,
                    "clicks": row.metrics.clicks,
                    "cost": row.metrics.cost_micros / 1000000
                })

        model = genai.GenerativeModel('gemini-pro')
        prompt = f"Generate a monthly performance report for {client.name}. \n\nGA4 Data: {analytics_data} \n\nGoogle Ads Data: {ads_data}"
        response = model.generate_content(prompt)

        return render_template('report.html', report=response.text, client_name=client.name)

    except GoogleAdsException as ex:
        return f"Google Ads API error: {ex}"
    except Exception as e:
        return f"An error occurred: {e}"

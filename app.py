from flask import Flask, render_template, jsonify, request, session, redirect, url_for
import fetchers
import os

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'filingmonitor-secret-2024')
PASSWORD = os.environ.get('APP_PASSWORD', '123Ei456Sex!')

COMPANIES = [
    {"name": "Taste Gourmet", "ticker": "8371", "exchange": "HKEX", "market": "Hong Kong GEM"},
    {"name": "Motio", "ticker": "MXO", "exchange": "ASX", "market": "Australia"},
    {"name": "Tasmea", "ticker": "TEA", "exchange": "ASX", "market": "Australia"},
    {"name": "Cuatroochenta", "ticker": "480", "exchange": "BME", "market": "Spain"},
    {"name": "Quants Research Institute", "ticker": "9552", "exchange": "TSE", "market": "Japan"},
    {"name": "Fountain", "ticker": "FOU", "exchange": "ENXTBR", "market": "Belgium"},
    {"name": "Autopartner", "ticker": "APR", "exchange": "WSE", "market": "Poland"},
    {"name": "Bango", "ticker": "BGO", "exchange": "AIM", "market": "UK"},
    {"name": "Ashtead Technology", "ticker": "AT", "exchange": "AIM", "market": "UK"},
    {"name": "M-UP Holdings", "ticker": "3441", "exchange": "TSE", "market": "Japan"},
]

def logged_in():
    return session.get('auth') == True

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = ''
    if request.method == 'POST':
        if request.form.get('password') == PASSWORD:
            session['auth'] = True
            return redirect(url_for('index'))
        error = 'Falsches Passwort'
    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/')
def index():
    if not logged_in():
        return redirect(url_for('login'))
    return render_template('index.html', companies=COMPANIES)

@app.route('/api/watchlist-filings', methods=['POST'])
def get_watchlist_filings():
    if not logged_in():
        return jsonify({'error': 'unauthorized'}), 401
    companies = request.get_json() or []
    all_filings = []
    for i, c in enumerate(companies):
        name = c.get('name', 'Unbekannt')
        url = c.get('url', '')
        if not url:
            continue
        ticker = f'WL{i}'
        filings = fetchers.fetch_generic(name, url, ticker)
        all_filings.extend(filings)
    all_filings.sort(key=lambda x: x.get('date', '') or '', reverse=True)
    return jsonify(all_filings)

@app.route('/api/filings')
def get_all_filings():
    if not logged_in():
        return jsonify({'error': 'unauthorized'}), 401
    all_filings = []
    for company in COMPANIES:
        filings = fetchers.fetch_filings(company)
        all_filings.extend(filings)
    all_filings.sort(key=lambda x: x.get('date', '') or '', reverse=True)
    return jsonify(all_filings)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)

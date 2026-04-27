"""
RwandAir — HR Business Intelligence Dashboard
Flask application entry point
"""

from flask import Flask, render_template, jsonify, request
from data_engine import (
    get_data, kpi_summary, turnover_by_dept, monthly_trend,
    exit_reasons, tenure_distribution_leavers, risk_summary,
    recruitment_summary, get_departments, get_months, cost_of_turnover
)

app = Flask(__name__)


# ── Warm up cache on startup ──────────────────────────────────────────────────
@app.before_request
def warmup():
    get_data()


# ── Pages ─────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html",
                           departments=get_departments(),
                           months=get_months())


@app.route("/workforce")
def workforce():
    return render_template("workforce.html",
                           departments=get_departments(),
                           months=get_months())


@app.route("/risk")
def risk():
    return render_template("risk.html",
                           departments=get_departments())


@app.route("/recruitment")
def recruitment():
    return render_template("recruitment.html")


# ── API endpoints ─────────────────────────────────────────────────────────────

@app.route("/api/kpis")
def api_kpis():
    dept  = request.args.get("dept", "All")
    month = request.args.get("month", "All")
    return jsonify(kpi_summary(dept, month))


@app.route("/api/turnover_by_dept")
def api_turnover_by_dept():
    return jsonify(turnover_by_dept())


@app.route("/api/monthly_trend")
def api_monthly_trend():
    dept = request.args.get("dept", "All")
    return jsonify(monthly_trend(dept))


@app.route("/api/exit_reasons")
def api_exit_reasons():
    return jsonify(exit_reasons())


@app.route("/api/tenure_dist")
def api_tenure_dist():
    return jsonify(tenure_distribution_leavers())


@app.route("/api/risk")
def api_risk():
    dept = request.args.get("dept", "All")
    return jsonify(risk_summary(dept))


@app.route("/api/recruitment")
def api_recruitment():
    return jsonify(recruitment_summary())


@app.route("/api/cost_of_turnover")
def api_cost_of_turnover():
    return jsonify(cost_of_turnover())


if __name__ == "__main__":
    # app.run(debug=True, port=5050)
    app.run(host="0.0.0.0", port=10000)

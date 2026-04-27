"""
GANDOKI Airways HR BI Dashboard — Data Engine
Handles all data loading, cleaning, and analytical computations.
"""

import pandas as pd
import numpy as np
from datetime import datetime, date
import os

DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "GANDOKI_HR_Data.xlsx")

# ── Reference constants ───────────────────────────────────────────────────────
INDUSTRY_TURNOVER = 15.0          # %
INDUSTRY_TTF = 42                 # days
INDUSTRY_ENGAGEMENT = 3.8         # /5
INDUSTRY_TRAINING_SPEND = 1400    # USD/emp/yr
INDUSTRY_PROMOTION_RATE = 15.0    # %
INDUSTRY_FIRST_YEAR_TURNOVER = 18.0  # %
REPLACEMENT_COST_MULTIPLIER = 1.5
REFERENCE_DATE = datetime(2026, 4, 1)  # "today" for tenure calcs


# ── Loaders ───────────────────────────────────────────────────────────────────

def _load_all():
    xl = pd.ExcelFile(DATA_PATH)
    emp   = xl.parse("Employees")
    mm    = xl.parse("Monthly_Metrics")
    perf  = xl.parse("Performance")
    rec   = xl.parse("Recruitment")
    train = xl.parse("Training")
    return emp, mm, perf, rec, train


def _clean_employees(emp: pd.DataFrame) -> pd.DataFrame:
    df = emp.copy()
    df["Hire_Date"]  = pd.to_datetime(df["Hire_Date"],  errors="coerce")
    df["Exit_Date"]  = pd.to_datetime(df["Exit_Date"],  errors="coerce")
    df["Salary"]     = pd.to_numeric(df["Salary"], errors="coerce").fillna(0)

    # Tenure in years (for active: up to ref date; for leavers: up to exit)
    end_date = df["Exit_Date"].where(df["Status"] != "Active", REFERENCE_DATE)
    df["Tenure_Years"] = ((end_date - df["Hire_Date"]).dt.days / 365).round(2)
    df["Tenure_Years"] = df["Tenure_Years"].clip(lower=0)

    # First-year flag
    df["First_Year_Leaver"] = (
        (df["Status"].isin(["Resigned", "Terminated"])) &
        (df["Tenure_Years"] < 1)
    )
    return df


def _clean_monthly(mm: pd.DataFrame) -> pd.DataFrame:
    df = mm.copy()
    df["Turnover_Rate"] = (df["Departures"] / df["Headcount"] * 100).round(2)
    df["Month_dt"] = pd.to_datetime(df["Month"], format="%Y-%m")
    return df


def _clean_recruitment(rec: pd.DataFrame) -> pd.DataFrame:
    df = rec.copy()
    df["Date_Opened"] = pd.to_datetime(df["Date_Opened"], errors="coerce")
    df["Date_Closed"] = pd.to_datetime(df["Date_Closed"], errors="coerce")
    closed = df["Date_Closed"].where(df["Status"] == "Closed", REFERENCE_DATE)
    df["Days_Open"] = (closed - df["Date_Opened"]).dt.days.clip(lower=0)
    df["Conversion_Rate"] = (df["Hires"] / df["Applicants"].replace(0, np.nan) * 100).round(1)
    return df


def _compute_flight_risk(emp: pd.DataFrame, perf: pd.DataFrame, train: pd.DataFrame) -> pd.DataFrame:
    """
    Flight Risk Score (0–100) based on 4 weighted factors:
      1. Tenure         (25%) — newer = higher risk
      2. Performance    (30%) — lower rating = higher risk
      3. Salary vs dept avg (25%) — below avg = higher risk
      4. Training hours (20%) — less training = higher risk
    """
    active = emp[emp["Status"] == "Active"].copy()

    # --- factor 1: tenure (0–25) ---
    active["f_tenure"] = np.where(
        active["Tenure_Years"] < 1, 25,
        np.where(active["Tenure_Years"] < 2, 20,
        np.where(active["Tenure_Years"] < 3, 15,
        np.where(active["Tenure_Years"] < 5, 8, 3)))
    )

    # --- factor 2: performance (0–30) ---
    perf_latest = perf.sort_values("Review_Date").groupby("Employee_ID").last().reset_index()
    active = active.merge(perf_latest[["Employee_ID", "Rating", "Potential"]], on="Employee_ID", how="left")
    active["Rating"] = active["Rating"].fillna(3)
    active["f_perf"] = ((6 - active["Rating"]) / 5 * 30).round(1)   # rating 1→30pts, rating 5→6pts

    # --- factor 3: salary vs dept avg (0–25) ---
    dept_avg_sal = active.groupby("Department")["Salary"].transform("mean")
    sal_ratio = active["Salary"] / dept_avg_sal
    active["f_salary"] = np.where(sal_ratio < 0.85, 25,
                          np.where(sal_ratio < 0.95, 18,
                          np.where(sal_ratio < 1.05, 10, 3)))

    # --- factor 4: training hours (0–20) ---
    train_hrs = train.groupby("Employee_ID")["Hours"].sum().reset_index(name="Total_Training_Hours")
    active = active.merge(train_hrs, on="Employee_ID", how="left")
    active["Total_Training_Hours"] = active["Total_Training_Hours"].fillna(0)
    active["f_training"] = np.where(
        active["Total_Training_Hours"] == 0, 20,
        np.where(active["Total_Training_Hours"] < 10, 15,
        np.where(active["Total_Training_Hours"] < 30, 8, 2))
    )

    active["Flight_Risk_Score"] = (
        active["f_tenure"] + active["f_perf"] + active["f_salary"] + active["f_training"]
    ).round(1)

    active["Risk_Category"] = np.where(
        active["Flight_Risk_Score"] >= 60, "High",
        np.where(active["Flight_Risk_Score"] >= 35, "Medium", "Low")
    )

    return active


# ── Public API ────────────────────────────────────────────────────────────────

_cache = {}

def get_data():
    """Load and cache all processed datasets."""
    if _cache:
        return _cache

    emp_raw, mm_raw, perf_raw, rec_raw, train_raw = _load_all()

    emp   = _clean_employees(emp_raw)
    mm    = _clean_monthly(mm_raw)
    perf  = perf_raw.copy()
    rec   = _clean_recruitment(rec_raw)
    train = train_raw.copy()
    risk  = _compute_flight_risk(emp, perf, train)

    _cache.update(dict(emp=emp, mm=mm, perf=perf, rec=rec, train=train, risk=risk))
    return _cache


# ── Aggregation helpers ───────────────────────────────────────────────────────

def kpi_summary(dept=None, month=None):
    d = get_data()
    mm = d["mm"].copy()
    emp = d["emp"].copy()
    rec = d["rec"].copy()
    train = d["train"].copy()
    risk = d["risk"].copy()

    if dept and dept != "All":
        mm = mm[mm["Department"] == dept]
        emp = emp[emp["Department"] == dept]
        rec = rec[rec["Department"] == dept]
        risk = risk[risk["Department"] == dept]

    if month and month != "All":
        mm = mm[mm["Month"] == month]

    total_active = emp[emp["Status"] == "Active"].shape[0]
    total_leavers = emp[emp["Status"].isin(["Resigned", "Terminated"])].shape[0]
    total_headcount = emp.shape[0]
    turnover_rate = round(total_leavers / total_headcount * 100, 1) if total_headcount else 0

    # Time to fill
    closed_rec = rec[rec["Status"] == "Closed"]
    avg_ttf = round(closed_rec["Days_Open"].mean(), 0) if not closed_rec.empty else 0

    # Engagement
    avg_engagement = round(mm["Engagement_Pulse_Score"].mean(), 2) if not mm.empty else 0

    # Training compliance (% employees with at least one cert)
    emp_ids = emp[emp["Status"] == "Active"]["Employee_ID"].unique()
    trained = train[train["Employee_ID"].isin(emp_ids) & (train["Certification"] == "Y")]
    trained_ids = trained["Employee_ID"].nunique()
    compliance = round(trained_ids / len(emp_ids) * 100, 1) if len(emp_ids) > 0 else 0

    # Flight risk counts
    high_risk = risk[risk["Risk_Category"] == "High"].shape[0]

    first_year = emp[emp["First_Year_Leaver"] == True].shape[0]
    fy_rate = round(first_year / total_leavers * 100, 1) if total_leavers else 0

    return {
        "total_active": total_active,
        "total_leavers": total_leavers,
        "turnover_rate": turnover_rate,
        "avg_ttf": int(avg_ttf),
        "avg_engagement": avg_engagement,
        "training_compliance": compliance,
        "high_risk_employees": high_risk,
        "first_year_turnover_rate": fy_rate,
        # vs industry
        "industry_turnover": INDUSTRY_TURNOVER,
        "industry_ttf": INDUSTRY_TTF,
        "industry_engagement": INDUSTRY_ENGAGEMENT,
    }


def turnover_by_dept():
    d = get_data()
    emp = d["emp"]
    grp = emp.groupby("Department").agg(
        Headcount=("Employee_ID", "count"),
        Leavers=("Status", lambda x: (x.isin(["Resigned", "Terminated"])).sum()),
        Avg_Tenure=("Tenure_Years", "mean"),
        Avg_Salary=("Salary", "mean"),
    ).reset_index()
    grp["Turnover_Pct"] = (grp["Leavers"] / grp["Headcount"] * 100).round(1)
    grp["Avg_Tenure"] = grp["Avg_Tenure"].round(1)
    grp["Avg_Salary"] = grp["Avg_Salary"].round(0).astype(int)
    return grp.sort_values("Turnover_Pct", ascending=False).to_dict("records")


def monthly_trend(dept=None):
    d = get_data()
    mm = d["mm"].copy()
    if dept and dept != "All":
        mm = mm[mm["Department"] == dept]
    trend = mm.groupby("Month").agg(
        Headcount=("Headcount", "sum"),
        New_Hires=("New_Hires", "sum"),
        Departures=("Departures", "sum"),
        Absenteeism=("Absenteeism_Pct", "mean"),
        Overtime=("Avg_Overtime_Hours", "mean"),
        Engagement=("Engagement_Pulse_Score", "mean"),
    ).reset_index()
    trend["Turnover_Rate"] = (trend["Departures"] / trend["Headcount"] * 100).round(2)
    trend = trend.sort_values("Month")
    return trend.to_dict("records")


def exit_reasons():
    d = get_data()
    emp = d["emp"]
    leavers = emp[emp["Status"].isin(["Resigned", "Terminated"]) & emp["Exit_Reason"].notna()]
    reasons = leavers["Exit_Reason"].value_counts().reset_index()
    reasons.columns = ["Reason", "Count"]
    reasons["Pct"] = (reasons["Count"] / reasons["Count"].sum() * 100).round(1)
    return reasons.to_dict("records")


def tenure_distribution_leavers():
    d = get_data()
    emp = d["emp"]
    leavers = emp[emp["Status"].isin(["Resigned", "Terminated"])].copy()
    bins = [0, 1, 2, 3, 5, 10, 50]
    labels = ["<1 yr", "1–2 yrs", "2–3 yrs", "3–5 yrs", "5–10 yrs", "10+ yrs"]
    leavers["Tenure_Band"] = pd.cut(leavers["Tenure_Years"], bins=bins, labels=labels, right=False)
    dist = leavers["Tenure_Band"].value_counts().reindex(labels).fillna(0).reset_index()
    dist.columns = ["Band", "Count"]
    return dist.to_dict("records")


def risk_summary(dept=None):
    d = get_data()
    risk = d["risk"].copy()
    if dept and dept != "All":
        risk = risk[risk["Department"] == dept]

    summary = risk.groupby(["Department", "Risk_Category"]).size().reset_index(name="Count")
    totals = risk.groupby("Department").size().reset_index(name="Total")
    summary = summary.merge(totals, on="Department")
    summary["Pct"] = (summary["Count"] / summary["Total"] * 100).round(1)

    overall = risk["Risk_Category"].value_counts().reset_index()
    overall.columns = ["Risk_Category", "Count"]
    overall["Pct"] = (overall["Count"] / overall["Count"].sum() * 100).round(1)

    top_at_risk = risk[risk["Risk_Category"] == "High"].nlargest(10, "Flight_Risk_Score")[
        ["Employee_ID", "First_Name", "Last_Name", "Department", "Job_Title",
         "Tenure_Years", "Salary", "Flight_Risk_Score", "Potential"]
    ].to_dict("records")

    return {
        "by_dept": summary.to_dict("records"),
        "overall": overall.to_dict("records"),
        "top_at_risk": top_at_risk,
    }


def recruitment_summary():
    d = get_data()
    rec = d["rec"]

    by_dept = rec.groupby(["Department", "Status"]).agg(
        Count=("Requisition_ID", "count"),
        Avg_Applicants=("Applicants", "mean"),
        Avg_Hires=("Hires", "mean"),
        Avg_Days_Open=("Days_Open", "mean"),
    ).reset_index()

    open_req = rec[rec["Status"] == "Open"].copy()
    open_req["Days_Open"] = open_req["Days_Open"].astype(int)
    open_req["Aging_Flag"] = np.where(open_req["Days_Open"] > 60, "Aged", "Normal")

    funnel = {
        "total_requisitions": len(rec),
        "open": int((rec["Status"] == "Open").sum()),
        "closed": int((rec["Status"] == "Closed").sum()),
        "total_applicants": int(rec["Applicants"].sum()),
        "total_hires": int(rec["Hires"].sum()),
        "overall_conversion": round(rec["Hires"].sum() / max(rec["Applicants"].sum(), 1) * 100, 1),
        "avg_ttf_closed": round(rec[rec["Status"] == "Closed"]["Days_Open"].mean(), 0),
        "aged_open_count": int((open_req["Days_Open"] > 60).sum()),
    }

    return {
        "by_dept": by_dept.to_dict("records"),
        "open_reqs": open_req[["Requisition_ID", "Department", "Job_Title", "Date_Opened", "Days_Open", "Applicants", "Aging_Flag"]].to_dict("records"),
        "funnel": funnel,
    }


def get_departments():
    d = get_data()
    return sorted(d["emp"]["Department"].unique().tolist())


def get_months():
    d = get_data()
    return sorted(d["mm"]["Month"].unique().tolist())


def cost_of_turnover():
    """Calculate total annual cost of employee turnover."""
    d = get_data()
    emp = d["emp"]
    leavers = emp[emp["Status"].isin(["Resigned", "Terminated"])]
    avg_salary = emp["Salary"].mean()
    total_cost = len(leavers) * REPLACEMENT_COST_MULTIPLIER * avg_salary
    by_dept = (
        leavers.groupby("Department")
        .agg(Leavers=("Employee_ID", "count"), Avg_Salary=("Salary", "mean"))
        .reset_index()
    )
    by_dept["Replacement_Cost"] = (by_dept["Leavers"] * REPLACEMENT_COST_MULTIPLIER * by_dept["Avg_Salary"]).astype(int)
    return {
        "total_cost": int(total_cost),
        "total_leavers": len(leavers),
        "avg_salary": int(avg_salary),
        "by_dept": by_dept.to_dict("records"),
    }

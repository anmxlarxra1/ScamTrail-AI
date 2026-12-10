"""API, database, ML-prediction and CSV-upload tests (FastAPI TestClient + temp SQLite)."""
import io

FRAUD_TEXT = (
    "URGENT! Data entry work from home. Earn ₹45,000 per month. No interview, direct joining. "
    "Pay ₹999 registration fee to secure your internship. Share OTP to verify. WhatsApp only."
)
GENUINE_TEXT = (
    "Nimbus Analytics Pvt Ltd is hiring an Associate Software Engineer in Pune. You will design and build "
    "Python and SQL data services, review code with senior engineers and contribute to our cloud platform. "
    "Requirements: B.E./B.Tech, strong data structures, Git. Benefits: health insurance, learning budget. "
    "Selection: online coding assessment, two technical interviews and an HR discussion."
)


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok" and body["database"] == "connected" and body["rules_loaded"] == 20


def test_fraudulent_job_prediction(client, requires_model):
    r = client.post("/api/analyze", json={"scan_type": "quick", "job_text": FRAUD_TEXT})
    assert r.status_code == 201
    d = r.json()
    assert d["risk_level"] == "HIGH" and d["risk_score"] >= 60
    assert 0 <= d["ml_probability"] <= 1
    assert {"R01", "R05"} <= {i["rule_id"] for i in d["detected_indicators"]}
    assert d["suspicious_phrases"] and d["recommendations"] and d["explanation"]
    assert d["model_version"] != "unavailable"


def test_genuine_job_prediction(client, requires_model):
    r = client.post("/api/analyze", json={
        "scan_type": "detailed", "job_title": "Associate Software Engineer", "company_name": "Nimbus Analytics Pvt Ltd",
        "company_website": "https://nimbusanalytics.example", "recruiter_email": "kavya@nimbusanalytics.example",
        "salary_offered": "₹6-8 LPA", "job_text": GENUINE_TEXT,
    })
    assert r.status_code == 201
    d = r.json()
    assert d["risk_level"] == "LOW"
    assert d["prediction"] == "GENUINE"
    assert d["detected_indicators"] == []


def test_result_contains_required_keys(client):
    d = client.post("/api/analyze", json={"scan_type": "quick", "job_text": FRAUD_TEXT}).json()
    for key in ["job_title", "company_name", "risk_score", "risk_level", "ml_probability", "prediction",
                "detected_indicators", "suspicious_phrases", "explanation", "recommendations", "model_version",
                "score_breakdown", "disclaimer", "evidence_note"]:
        assert key in d


def test_missing_fields_are_handled(client):
    # detailed scan with only required fields
    r = client.post("/api/analyze", json={"scan_type": "detailed", "job_title": "Intern",
                                          "job_text": "Assist the team with research tasks and reports."})
    assert r.status_code == 201


def test_invalid_input_rejected(client):
    assert client.post("/api/analyze", json={"scan_type": "quick", "job_text": "too short"}).status_code == 422
    assert client.post("/api/analyze", json={"scan_type": "detailed", "job_text": "x" * 50}).status_code == 422
    r = client.post("/api/analyze", json={"scan_type": "detailed", "job_title": "A", "job_text": "x" * 50,
                                          "recruiter_email": "not-an-email"})
    assert r.status_code == 422 and "email" in r.json()["detail"].lower()
    assert client.post("/api/analyze", json={"scan_type": "quick", "job_text": "x" * 20001}).status_code == 422
    assert client.post("/api/analyze", json={"scan_type": "other", "job_text": FRAUD_TEXT}).status_code == 422


def test_database_storage_and_redaction(client):
    text = FRAUD_TEXT + " Send Aadhaar 1234 5678 9012 now."
    d = client.post("/api/analyze", json={"scan_type": "quick", "job_text": text}).json()
    item = client.get(f"/api/history/{d['id']}").json()
    assert item["id"] == d["id"] and item["risk_score"] == d["risk_score"]
    assert "1234 5678 9012" not in item["input"]["job_text_redacted"]
    assert "[REDACTED-AADHAAR]" in item["input"]["job_text_redacted"]


def test_recruiter_contact_masked(client):
    d = client.post("/api/analyze", json={"scan_type": "detailed", "job_title": "Clerk", "job_text": "Office clerk work. " * 3,
                                          "recruiter_email": "secret.person@gmail.com", "recruiter_phone": "+91 98765 43210"}).json()
    item = client.get(f"/api/history/{d['id']}").json()
    assert item["input"]["recruiter_email_masked"] == "s******@gmail.com"
    assert item["input"]["recruiter_phone_masked"].endswith("3210")
    assert "secret.person" not in str(item)


def test_history_retrieval_search_filter_sort(client):
    client.post("/api/analyze", json={"scan_type": "detailed", "job_title": "Zebra Unique Role",
                                      "company_name": "Zebracorp", "job_text": GENUINE_TEXT})
    r = client.get("/api/history", params={"search": "Zebra"})
    assert r.status_code == 200 and r.json()["total"] >= 1
    assert all("Zebra" in (i["job_title"] + i["company_name"]) for i in r.json()["items"])
    high = client.get("/api/history", params={"risk_level": "HIGH"}).json()["items"]
    assert all(i["risk_level"] == "HIGH" for i in high)
    asc = client.get("/api/history", params={"sort": "asc", "page_size": 100}).json()["items"]
    assert [i["id"] for i in asc] == sorted(i["id"] for i in asc)
    assert client.get("/api/history", params={"sort": "bogus"}).status_code == 422


def test_history_not_found_and_delete(client):
    assert client.get("/api/history/999999").status_code == 404
    d = client.post("/api/analyze", json={"scan_type": "quick", "job_text": FRAUD_TEXT}).json()
    assert client.delete(f"/api/history/{d['id']}").status_code == 204
    assert client.get(f"/api/history/{d['id']}").status_code == 404
    assert client.delete(f"/api/history/{d['id']}").status_code == 404


def test_csv_export_and_pdf(client):
    d = client.post("/api/analyze", json={"scan_type": "quick", "job_text": FRAUD_TEXT}).json()
    csv_r = client.get("/api/history/export/csv")
    assert csv_r.status_code == 200 and csv_r.headers["content-type"].startswith("text/csv")
    assert "risk_score" in csv_r.text.splitlines()[0]
    pdf = client.get(f"/api/history/{d['id']}/pdf")
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"


def test_csv_upload_bulk(client):
    csv_data = (
        "job_title,company_name,job_description\n"
        f"Data Entry,,\"{FRAUD_TEXT}\"\n"
        f"Engineer,Nimbus,\"{GENUINE_TEXT}\"\n"
        "Bad row,,short\n"
    )
    r = client.post("/api/analyze/bulk", files={"file": ("jobs.csv", io.BytesIO(csv_data.encode()), "text/csv")})
    assert r.status_code == 200
    d = r.json()
    assert d["total_rows"] == 3 and d["analyzed"] == 2 and d["failed"] == 1
    assert d["summary"]["HIGH"] >= 1


def test_csv_upload_validation(client):
    bad_ext = client.post("/api/analyze/bulk", files={"file": ("jobs.txt", io.BytesIO(b"a,b"), "text/plain")})
    assert bad_ext.status_code == 400
    no_text_col = client.post("/api/analyze/bulk", files={"file": ("jobs.csv", io.BytesIO(b"foo,bar\n1,2\n"), "text/csv")})
    assert no_text_col.status_code == 400
    empty = client.post("/api/analyze/bulk", files={"file": ("jobs.csv", io.BytesIO(b""), "text/csv")})
    assert empty.status_code == 400


def test_dashboard_and_analytics_use_database(client):
    stats = client.get("/api/dashboard/stats").json()
    hist_total = client.get("/api/history").json()["total"]
    assert stats["total_analyzed"] == hist_total
    assert stats["high_risk"] + stats["medium_risk"] + stats["low_risk"] == hist_total
    a = client.get("/api/analytics").json()
    assert sum(x["count"] for x in a["risk_distribution"]) == hist_total
    assert len(a["daily_trends"]) == 30


def test_feedback(client):
    d = client.post("/api/analyze", json={"scan_type": "quick", "job_text": FRAUD_TEXT}).json()
    r = client.post("/api/feedback", json={"analysis_id": d["id"], "user_label": "FRAUDULENT", "is_helpful": True})
    assert r.status_code == 201 and r.json()["user_label"] == "FRAUDULENT"
    assert client.post("/api/feedback", json={"analysis_id": 999999, "user_label": "GENUINE"}).status_code == 404
    assert client.post("/api/feedback", json={"user_label": "MAYBE"}).status_code == 422


def test_model_metrics_endpoint(client, requires_model):
    d = client.get("/api/model/metrics").json()
    tm = d["metrics"]["test_metrics"]
    for k in ["accuracy", "precision", "recall", "f1_score", "roc_auc", "confusion_matrix"]:
        assert k in tm


def test_demo_mode_and_assistant(client):
    ex = client.get("/api/demo/examples").json()
    assert len(ex["examples"]) >= 35 and all(e["synthetic"] for e in ex["examples"])
    assert client.post("/api/demo/load").json()["created"] == len(ex["examples"])
    st = client.get("/api/assistant/status").json()
    assert st["mode"] == "local"
    r = client.post("/api/assistant/chat", json={"message": "Is asking for registration fees suspicious?"}).json()
    assert r["mode"] == "local" and "fee" in r["reply"].lower()

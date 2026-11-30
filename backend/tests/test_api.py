"""Comprehensive API & service tests for TenderLens FastAPI backend."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from app.main import app


def test_full_procurement_workflow():
    with TestClient(app) as client:
        # 1. Health & Settings
        h = client.get("/api/health")
        assert h.status_code == 200
        assert h.json()["status"] == "ok"
        assert h.json()["tinyfish_configured"] is True

        settings = client.get("/api/settings")
        assert settings.status_code == 200
        assert settings.json()["integrations"]["tinyfish_configured"] is True

        # 2. Auth demo login & register
        login_res = client.post("/api/auth/login", json={"email": "demo@tenderlens.ai", "password": "demo1234"})
        assert login_res.status_code == 200
        assert login_res.json()["user"]["email"] == "demo@tenderlens.ai"

        # 3. Dashboard summary
        dash = client.get("/api/dashboard/summary")
        assert dash.status_code == 200
        assert dash.json()["kpis"]["total_tenders"] >= 3

        # 4. Tenders list & save toggle
        tenders = client.get("/api/tenders").json()["tenders"]
        assert len(tenders) >= 3
        tid = tenders[0]["tender_id"]
        save_res = client.post(f"/api/tenders/{tid}/save")
        assert save_res.status_code == 200

        # 5. Sample PDF analysis (PyMuPDF extraction + structured requirements + page citations)
        res = client.post("/api/analyzer/analyze-sample")
        assert res.status_code == 200
        analysis = res.json()["analysis"]
        assert analysis["page_count"] == 3
        assert len(analysis["critical_requirements"]) >= 1
        assert analysis["critical_requirements"][0]["source_page"] is not None

        # 6. Compliance checker (matrix, missing evidence vs non-compliant, human approval flag)
        vendors = client.get("/api/vendors").json()["vendors"]
        assert len(vendors) >= 1
        cmp_res = client.post(
            "/api/compliance/check",
            json={"tender_id": res.json()["tender_id"], "vendor_id": vendors[0]["vendor_id"]},
        )
        assert cmp_res.status_code == 200
        report = cmp_res.json()["report"]
        assert report["human_approval_required"] is True
        valid_statuses = {"Compliant", "Non-Compliant", "Needs Review", "Missing Evidence"}
        assert all(row["status"] in valid_statuses for row in report["matrix"])

        # 7. Comparison & Monitoring
        comp = client.post("/api/comparison", json={"tender_ids": [t["tender_id"] for t in tenders[:2]]})
        assert comp.status_code == 200
        assert comp.json()["compared_count"] == 2

        alerts = client.get("/api/monitoring/alerts")
        assert alerts.status_code == 200
        assert "alerts" in alerts.json()

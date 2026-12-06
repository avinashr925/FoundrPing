"""Full end-to-end API smoke test matching the assignment acceptance flow."""

from fastapi.testclient import TestClient

from backend.main import app


def test_full_end_to_end_outreach_flow():
    headers = {"X-Session-Id": "pytest-e2e-session"}
    with TestClient(app) as client:
        # 1. Health & seeded DB
        h = client.get("/api/health")
        assert h.status_code == 200
        h_json = h.json()
        assert h_json["startups_verified"] >= 60
        assert h_json["real_founder_send_enabled"] is False

        # 2. Sample profile -> confirm
        sp = client.get("/api/profile/sample").json()
        conf = client.post("/api/profile/confirm", json=sp, headers=headers)
        assert conf.status_code == 200
        assert conf.json()["name"] == sp["name"]

        # 3. Ranked founders with reasons
        ranked = client.get("/api/founders?limit=10", headers=headers)
        assert ranked.status_code == 200
        items = ranked.json()["items"]
        assert len(items) >= 5
        assert items[0]["score_breakdown"]["total_score"] > 0
        assert len(items[0]["why_this_person"]) >= 1

        # 4. Open a founder profile
        first_id = items[0]["founder"]["id"]
        detail = client.get(f"/api/founders/{first_id}", headers=headers)
        assert detail.status_code == 200
        assert detail.json()["founder"]["verified"] is True

        # 5. Generate 5 grounded emails
        top5_ids = [it["founder"]["id"] for it in items[:5]]
        gen = client.post(
            "/api/emails/generate",
            json={"founder_ids": top5_ids, "tone": "friendly", "use_ollama": False},
            headers=headers,
        )
        assert gen.status_code == 200
        emails = gen.json()
        assert len(emails) == 5
        assert all(e["validation_passed"] for e in emails)
        assert all(len(e["facts_used"]) >= 1 for e in emails)

        # 6. Edit one email
        target_email = emails[0]
        upd = client.put(
            f"/api/emails/{target_email['id']}",
            json={
                "subject": target_email["subject"],
                "body": target_email["body"],
                "status": "Marked as sent",
            },
            headers=headers,
        )
        assert upd.status_code == 200
        assert upd.json()["status"] == "Marked as sent"

        # 7. Test-send gracefully reports disabled state when SMTP unset
        ts = client.post(f"/api/emails/{target_email['id']}/test-send", headers=headers)
        assert ts.status_code == 200
        assert ts.json()["real_founder_send_blocked"] is True

        # 8. Track outreach statuses + export CSV
        tr = client.post(
            "/api/outreach",
            json={
                "founder_id": top5_ids[0],
                "email_subject": target_email["subject"],
                "email_body": target_email["body"],
                "status": "Sent",
                "notes": "Sent via mail client",
                "last_contacted_date": "2026-11-28",
                "match_score": items[0]["score_breakdown"]["total_score"],
            },
            headers=headers,
        )
        assert tr.status_code == 200
        tr_json = tr.json()
        assert tr_json["followup_suggested"] is True
        assert tr_json["suggested_followup_template"]

        patch_res = client.patch(
            f"/api/outreach/{tr_json['id']}",
            json={"status": "Replied", "notes": "Founder replied for a 15-min call!"},
            headers=headers,
        )
        assert patch_res.status_code == 200
        assert patch_res.json()["status"] == "Replied"

        csv_res = client.get("/api/outreach/export.csv", headers=headers)
        assert csv_res.status_code == 200
        assert "founder_name,startup_name,status" in csv_res.text
        assert "Replied" in csv_res.text

        # Cleanup test session
        client.delete("/api/profile", headers=headers)

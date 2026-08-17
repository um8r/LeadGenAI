def test_root_endpoint_reports_demo_mode(client):
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.json()
    assert body["app"] == "LeadGenAI"
    assert "demo_mode" in body
    assert "claude_configured" in body


def test_health_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_create_campaign_endpoint(client):
    resp = client.post("/api/campaigns", json={
        "name": "Test Campaign",
        "target_industry": "Restaurants",
        "target_location": "Austin, TX",
    })
    assert resp.status_code == 200
    body = resp.json()
    assert body["name"] == "Test Campaign"
    assert "id" in body


def test_get_missing_campaign_404s(client):
    resp = client.get("/api/campaigns/99999")
    assert resp.status_code == 404


def test_generate_leads_demo_mode_creates_leads(client, monkeypatch):
    # No ANTHROPIC_API_KEY configured in tests -> pipeline should still
    # succeed via rule-based fallbacks (demo mode requirement).
    create_resp = client.post("/api/campaigns", json={
        "name": "AI Automation for Restaurants",
        "target_industry": "Restaurants",
        "target_location": "Austin, TX",
        "ideal_customer_description": "Restaurants that could use AI automation.",
        "target_role": "Owner",
        "min_company_size": 1,
        "max_company_size": 200,
    })
    campaign_id = create_resp.json()["id"]

    gen_resp = client.post(f"/api/campaigns/{campaign_id}/generate", params={"limit": 5})
    assert gen_resp.status_code == 200
    leads = gen_resp.json()
    assert len(leads) == 5
    for lead in leads:
        assert lead["lead_status"] in ("Hot", "Qualified", "Potential", "Low Priority")
        assert 0 <= lead["lead_score"] <= 100


def test_list_and_filter_leads(client):
    create_resp = client.post("/api/campaigns", json={"name": "C1", "target_industry": "Restaurants"})
    campaign_id = create_resp.json()["id"]
    client.post(f"/api/campaigns/{campaign_id}/generate", params={"limit": 3})

    all_leads = client.get("/api/leads").json()
    assert len(all_leads) >= 3

    filtered = client.get("/api/leads", params={"industry": "Restaurants"}).json()
    assert all("restaurant" in l["industry"].lower() for l in filtered)


def test_update_lead_endpoint(client):
    create_resp = client.post("/api/campaigns", json={"name": "C1"})
    campaign_id = create_resp.json()["id"]
    leads = client.post(f"/api/campaigns/{campaign_id}/generate", params={"limit": 1}).json()
    lead_id = leads[0]["id"]

    resp = client.put(f"/api/leads/{lead_id}", json={"lead_status": "Hot"})
    assert resp.status_code == 200
    assert resp.json()["lead_status"] == "Hot"


def test_update_missing_lead_404s(client):
    resp = client.put("/api/leads/99999", json={"lead_status": "Hot"})
    assert resp.status_code == 404


def test_approve_outreach_requires_valid_decision(client):
    create_resp = client.post("/api/campaigns", json={"name": "C1"})
    campaign_id = create_resp.json()["id"]
    leads = client.post(f"/api/campaigns/{campaign_id}/generate", params={"limit": 1}).json()
    lead_id = leads[0]["id"]

    bad = client.post(f"/api/leads/{lead_id}/approve-outreach", params={"decision": "Maybe"})
    assert bad.status_code == 400

    good = client.post(f"/api/leads/{lead_id}/approve-outreach", params={"decision": "Approved"})
    assert good.status_code == 200
    assert good.json()["outreach_status"] == "Approved"


def test_delete_lead_endpoint(client):
    create_resp = client.post("/api/campaigns", json={"name": "C1"})
    campaign_id = create_resp.json()["id"]
    leads = client.post(f"/api/campaigns/{campaign_id}/generate", params={"limit": 1}).json()
    lead_id = leads[0]["id"]

    resp = client.delete(f"/api/leads/{lead_id}")
    assert resp.status_code == 200
    assert client.get(f"/api/leads/{lead_id}").status_code == 404


def test_export_csv(client):
    create_resp = client.post("/api/campaigns", json={"name": "C1"})
    campaign_id = create_resp.json()["id"]
    client.post(f"/api/campaigns/{campaign_id}/generate", params={"limit": 2})

    resp = client.get("/api/leads/export", params={"scope": "all"})
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/csv")
    assert "Company" in resp.text


def test_analytics_endpoint(client):
    resp = client.get("/api/analytics")
    assert resp.status_code == 200
    body = resp.json()
    assert "total_leads" in body
    assert "qualification_rate" in body


def test_invalid_campaign_input_rejected(client):
    resp = client.post("/api/campaigns", json={"target_industry": "Restaurants"})  # missing required "name"
    assert resp.status_code == 422

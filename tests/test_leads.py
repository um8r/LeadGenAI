from backend import crud, schemas


def test_create_campaign(db_session):
    campaign_in = schemas.CampaignCreate(
        name="Test Campaign", target_industry="Restaurants", target_location="Austin, TX",
    )
    campaign = crud.create_campaign(db_session, campaign_in)
    assert campaign.id is not None
    assert campaign.name == "Test Campaign"


def test_create_lead_and_fetch(db_session):
    campaign = crud.create_campaign(db_session, schemas.CampaignCreate(name="C1"))
    lead = crud.create_lead(db_session, campaign.id, {
        "company_name": "Acme Co", "lead_score": 82, "lead_status": "Qualified",
    })
    fetched = crud.get_lead(db_session, lead.id)
    assert fetched is not None
    assert fetched.company_name == "Acme Co"
    assert fetched.lead_score == 82


def test_update_lead(db_session):
    campaign = crud.create_campaign(db_session, schemas.CampaignCreate(name="C1"))
    lead = crud.create_lead(db_session, campaign.id, {"company_name": "Acme Co"})
    updated = crud.update_lead(db_session, lead.id, schemas.LeadUpdate(lead_status="Hot"))
    assert updated.lead_status == "Hot"


def test_delete_lead(db_session):
    campaign = crud.create_campaign(db_session, schemas.CampaignCreate(name="C1"))
    lead = crud.create_lead(db_session, campaign.id, {"company_name": "Acme Co"})
    assert crud.delete_lead(db_session, lead.id) is True
    assert crud.get_lead(db_session, lead.id) is None


def test_delete_missing_lead_returns_false(db_session):
    assert crud.delete_lead(db_session, 9999) is False


def test_get_leads_filters_by_status(db_session):
    campaign = crud.create_campaign(db_session, schemas.CampaignCreate(name="C1"))
    crud.create_lead(db_session, campaign.id, {"company_name": "Hot Co", "lead_status": "Hot"})
    crud.create_lead(db_session, campaign.id, {"company_name": "Cold Co", "lead_status": "Low Priority"})
    hot_leads = crud.get_leads(db_session, status="Hot")
    assert len(hot_leads) == 1
    assert hot_leads[0].company_name == "Hot Co"


def test_approve_outreach(db_session):
    campaign = crud.create_campaign(db_session, schemas.CampaignCreate(name="C1"))
    lead = crud.create_lead(db_session, campaign.id, {"company_name": "Acme Co"})
    assert lead.outreach_status == "Pending Review"
    updated = crud.approve_outreach(db_session, lead.id, "Approved")
    assert updated.outreach_status == "Approved"


def test_analytics_empty_db(db_session):
    result = crud.get_analytics(db_session)
    assert result["total_leads"] == 0
    assert result["average_score"] == 0.0
    assert result["qualification_rate"] == 0.0


def test_analytics_computes_rates(db_session):
    campaign = crud.create_campaign(db_session, schemas.CampaignCreate(name="C1"))
    crud.create_lead(db_session, campaign.id, {"company_name": "A", "lead_status": "Hot", "lead_score": 95})
    crud.create_lead(db_session, campaign.id, {"company_name": "B", "lead_status": "Low Priority", "lead_score": 10})
    result = crud.get_analytics(db_session)
    assert result["total_leads"] == 2
    assert result["hot_leads"] == 1
    assert result["qualification_rate"] == 50.0

"""Creates the default demo campaign ("AI Automation for Restaurants") and
runs the full pipeline to generate its demo leads. Safe to re-run - it
only seeds if that campaign doesn't already exist.

Usage: python seed_demo.py
"""
from backend.database import SessionLocal, init_db
from backend import crud, schemas, models
from backend.services.pipeline import run_pipeline_for_campaign

DEMO_CAMPAIGN_NAME = "AI Automation for Restaurants"


def main() -> None:
    init_db()
    db = SessionLocal()
    try:
        existing = db.query(models.Campaign).filter(models.Campaign.name == DEMO_CAMPAIGN_NAME).first()
        if existing:
            print(f"Demo campaign already exists (id={existing.id}), skipping seed.")
            return

        campaign_in = schemas.CampaignCreate(
            name=DEMO_CAMPAIGN_NAME,
            target_industry="Restaurants",
            target_location="Austin, TX",
            target_keywords="AI customer support, automation, online ordering",
            ideal_customer_description=(
                "Restaurants that may benefit from AI customer support, automation, "
                "or online ordering assistance."
            ),
            target_role="Owner",
            min_company_size=1,
            max_company_size=200,
        )
        campaign = crud.create_campaign(db, campaign_in, is_demo=True)
        leads = run_pipeline_for_campaign(db, campaign, limit=15)
        print(f"Seeded demo campaign id={campaign.id} with {len(leads)} demo leads.")
    finally:
        db.close()


if __name__ == "__main__":
    main()

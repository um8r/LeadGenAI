"""Lead discovery layer.

`LeadSource` is a provider-agnostic interface. The only implementation
shipped here is a safe, clearly-labeled demo data source so the app is
fully testable with no external services configured. Real providers
(business directories, CRM APIs, company-data APIs, search APIs) can be
added later by implementing the same interface - nothing else in the
pipeline needs to change.
"""
from __future__ import annotations

import random
from abc import ABC, abstractmethod
from typing import List

DEMO_RESTAURANT_COMPANIES = [
    {"company_name": "Bella Vista Trattoria", "website": "bellavistatrattoria.example.com", "industry": "Restaurants", "location": "Austin, TX", "company_size": "11-50", "contact_name": "Unknown", "contact_role": "Owner"},
    {"company_name": "Golden Wok Express", "website": "goldenwokexpress.example.com", "industry": "Restaurants", "location": "Austin, TX", "company_size": "1-10", "contact_name": "Unknown", "contact_role": "General Manager"},
    {"company_name": "The Copper Grill", "website": "coppergrill.example.com", "industry": "Restaurants", "location": "Dallas, TX", "company_size": "11-50", "contact_name": "Unknown", "contact_role": "Owner"},
    {"company_name": "Sunrise Diner Co.", "website": "sunrisediner.example.com", "industry": "Restaurants", "location": "Dallas, TX", "company_size": "1-10", "contact_name": "Unknown", "contact_role": "Manager"},
    {"company_name": "Casa Del Sol Cantina", "website": "casadelsol.example.com", "industry": "Restaurants", "location": "San Antonio, TX", "company_size": "11-50", "contact_name": "Unknown", "contact_role": "Owner"},
    {"company_name": "Blue Harbor Seafood", "website": "blueharborseafood.example.com", "industry": "Restaurants", "location": "Houston, TX", "company_size": "51-200", "contact_name": "Unknown", "contact_role": "Operations Director"},
    {"company_name": "Northside Pizza Kitchen", "website": "northsidepizza.example.com", "industry": "Restaurants", "location": "Austin, TX", "company_size": "1-10", "contact_name": "Unknown", "contact_role": "Owner"},
    {"company_name": "Emerald Noodle House", "website": "emeraldnoodle.example.com", "industry": "Restaurants", "location": "Austin, TX", "company_size": "11-50", "contact_name": "Unknown", "contact_role": "General Manager"},
    {"company_name": "The Rustic Fork", "website": "therusticfork.example.com", "industry": "Restaurants", "location": "Round Rock, TX", "company_size": "11-50", "contact_name": "Unknown", "contact_role": "Owner"},
    {"company_name": "Maple & Main Cafe", "website": "mapleandmain.example.com", "industry": "Restaurants", "location": "Austin, TX", "company_size": "1-10", "contact_name": "Unknown", "contact_role": "Owner"},
    {"company_name": "Little Saigon Kitchen", "website": "littlesaigonkitchen.example.com", "industry": "Restaurants", "location": "Houston, TX", "company_size": "11-50", "contact_name": "Unknown", "contact_role": "Manager"},
    {"company_name": "Prime & Pepper Steakhouse", "website": "primeandpepper.example.com", "industry": "Restaurants", "location": "Dallas, TX", "company_size": "51-200", "contact_name": "Unknown", "contact_role": "Operations Director"},
    {"company_name": "Riverside Taco Bar", "website": "riversidetaco.example.com", "industry": "Restaurants", "location": "San Antonio, TX", "company_size": "1-10", "contact_name": "Unknown", "contact_role": "Owner"},
    {"company_name": "Harvest Table Bistro", "website": "harvesttable.example.com", "industry": "Restaurants", "location": "Austin, TX", "company_size": "11-50", "contact_name": "Unknown", "contact_role": "General Manager"},
    {"company_name": "The Daily Brew & Bites", "website": "dailybrewbites.example.com", "industry": "Restaurants", "location": "Austin, TX", "company_size": "1-10", "contact_name": "Unknown", "contact_role": "Owner"},
]

DEMO_GENERIC_POOL = [
    {"company_name": "Northgate Logistics", "website": "northgatelogistics.example.com", "industry": "Logistics", "location": "Chicago, IL", "company_size": "51-200", "contact_name": "Unknown", "contact_role": "Operations Manager"},
    {"company_name": "Brightline Dental Group", "website": "brightlinedental.example.com", "industry": "Healthcare", "location": "Denver, CO", "company_size": "11-50", "contact_name": "Unknown", "contact_role": "Practice Manager"},
    {"company_name": "Ferro Manufacturing Co.", "website": "ferromanufacturing.example.com", "industry": "Manufacturing", "location": "Cleveland, OH", "company_size": "51-200", "contact_name": "Unknown", "contact_role": "Plant Manager"},
    {"company_name": "Clearwater Legal Partners", "website": "clearwaterlegal.example.com", "industry": "Legal Services", "location": "Miami, FL", "company_size": "11-50", "contact_name": "Unknown", "contact_role": "Managing Partner"},
    {"company_name": "Summit Peak Realty", "website": "summitpeakrealty.example.com", "industry": "Real Estate", "location": "Denver, CO", "company_size": "1-10", "contact_name": "Unknown", "contact_role": "Broker"},
    {"company_name": "Ironclad Fitness Studios", "website": "ironcladfitness.example.com", "industry": "Fitness", "location": "Chicago, IL", "company_size": "11-50", "contact_name": "Unknown", "contact_role": "Owner"},
]


class LeadSource(ABC):
    """Interface every lead discovery provider implements."""

    @abstractmethod
    def find_companies(
        self,
        industry: str,
        location: str,
        keywords: str,
        limit: int = 15,
    ) -> List[dict]:
        """Return a list of raw company dicts (company_name, website,
        industry, location, company_size, contact_name, contact_role)."""
        raise NotImplementedError


class DemoLeadSource(LeadSource):
    """Safe, clearly-labeled demo/public-data provider.

    Ships with a curated restaurant dataset (matching the default demo
    campaign) plus a small generic pool for other industries, so the app
    stays fully testable without any external API configured. Results are
    NEVER presented as real discovered leads - every record from this
    source is flagged is_demo=True upstream.
    """

    def find_companies(self, industry: str, location: str, keywords: str, limit: int = 15) -> List[dict]:
        industry_lower = (industry or "").lower()
        if "restaurant" in industry_lower or not industry:
            pool = DEMO_RESTAURANT_COMPANIES
        else:
            pool = DEMO_GENERIC_POOL + DEMO_RESTAURANT_COMPANIES

        pool = list(pool)
        random.Random(42).shuffle(pool)
        return pool[:limit]


def get_lead_source(demo_mode: bool) -> LeadSource:
    """Factory. Real providers would be selected here based on config
    (e.g. env vars naming a directory/CRM/search API) once one is wired
    up; until then this always returns the demo source."""
    return DemoLeadSource()

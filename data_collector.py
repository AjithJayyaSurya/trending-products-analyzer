# data_collector.py
import requests
import pandas as pd
import json
from datetime import datetime, timedelta
import logging
from typing import List, Dict, Optional
import random
import re

from config import API_KEYS, API_ENDPOINTS

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DataCollector:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'
        })

    # ============================================================
    # 🟢 OFFLINE BUSINESS DATA (NO API KEY REQUIRED)
    # ============================================================
    def _generate_fake_businesses(self, location: str, category: str, limit: int):
        fake_businesses = []
        for i in range(limit):
            fake_businesses.append({
                "id": f"fake_{i}",
                "name": f"{category.title()} Shop {i} - {location}",
                "rating": round(random.uniform(3.0, 5.0), 1),
                "review_count": random.randint(20, 500),
                "price": random.choice(["$", "$$", "$$$"]),
                "phone": "1234567890",
                "distance": random.randint(100, 5000),
                "url": "https://example.com",
                "image_url": "",
                "latitude": 12.9716 + (i * 0.001),
                "longitude": 80.1590 + (i * 0.001),
                "address": f"Sample Address {i}, {location}",
                "city": location,
                "state": "TN",
                "zip_code": "000000",
                "categories": category,
                "transactions": "pickup",
                "is_closed": False
            })
        return pd.DataFrame(fake_businesses)

    # ============================================================
    # 🟢 MAIN FUNCTION — USES OFFLINE MODE WHEN NO API KEY
    # ============================================================
    def get_yelp_businesses(self, location: str, term: str = None,
                            categories: str = None, limit: int = 10) -> pd.DataFrame:

        category = categories or term or "business"

        # No API key → offline fallback
        if not API_KEYS['yelp']:
            logger.warning("⚠ No Yelp API key found → Using OFFLINE SIMULATED DATA")
            return self._generate_fake_businesses(location, category, limit)

        # REAL API MODE (only if key exists)
        headers = {'Authorization': f"Bearer {API_KEYS['yelp']}"}
        params = {"location": location, "limit": limit}

        try:
            response = self.session.get(API_ENDPOINTS['yelp_search'],
                                        headers=headers, params=params)
            response.raise_for_status()
            data = response.json()
            businesses = data.get("businesses", [])
            return pd.DataFrame(businesses)
        except Exception as e:
            logger.error(f"❌ Yelp API Error: {e}")
            return pd.DataFrame()

    # ============================================================
    # 🟢 SIMULATED TREND DATA
    # ============================================================
    def get_twitter_trends(self, location: str, count: int = 20) -> pd.DataFrame:
        if not API_KEYS['twitter_bearer']:
            logger.warning("⚠ No Twitter API Key → Using simulated trends")

            trending_items = [
                "coffee", "pizza", "yoga", "cleaning",
                "haircut", "spa", "tutoring", "car wash"
            ]

            fake_data = []
            for item in trending_items:
                fake_data.append({
                    "product": item,
                    "source": "simulated",
                    "text": f"People searching for {item} in {location}",
                    "created_at": datetime.now() - timedelta(hours=random.randint(0, 48)),
                    "retweets": random.randint(0, 100),
                    "likes": random.randint(0, 200),
                    "hashtags": [item, location.replace(",", "")]
                })

            return pd.DataFrame(fake_data)

        return pd.DataFrame()  # Real API not used

    # ============================================================
    # 🟢 SIMULATED GOOGLE TRENDS
    # ============================================================
    def get_google_trends(self, location: str):
        logger.warning("⚠ Using simulated Google trends")

        products = ["coffee", "pizza", "spa", "yoga", "tutoring", "cleaning"]
        data = []

        for p in products:
            data.append({
                "product": p,
                "interest_score": random.randint(20, 100),
                "source": "google_simulated",
                "location": location,
                "timeframe": "7-days"
            })

        return pd.DataFrame(data)

    # ============================================================
    # 🟢 SIMULATED PRICE SCRAPER
    # ============================================================
    def scrape_local_prices(self, product: str, location: str):
        logger.warning("⚠ Using simulated prices")

        prices = []
        for i in range(6):
            prices.append({
                "product": product,
                "business_name": f"{product.title()} Store {i}",
                "price": random.randint(50, 500),
                "rating": round(random.uniform(3.0, 5.0), 1),
                "reviews": random.randint(10, 500),
                "address": f"Area {i}, {location}",
                "source": "simulated",
                "url": "https://example.com"
            })

        return pd.DataFrame(prices)
    # ============================================================
    # 🟢 OFFLINE FAKE YELP REVIEWS (NO REAL API KEY REQUIRED)
    # ============================================================
    def get_yelp_reviews(self, business_id: str, limit: int = 10) -> pd.DataFrame:
        """
        Returns simulated reviews so that sentiment analysis works even without real API keys.
        """

        logger.warning("⚠ No Yelp API key → Using simulated fake reviews")

        fake_reviews = []
        sample_texts = [
            "Great service and very friendly staff!",
            "The place was clean and comfortable. Highly recommend.",
            "Food quality was average, could improve.",
            "Amazing experience! Will visit again.",
            "Customer service was slow. Not satisfied.",
            "Best shop in this area! Loved it.",
            "Price is a bit high but worth the quality.",
            "Terrible experience. Not recommended.",
            "Loved the ambience and the quick service.",
            "Fantastic! Five stars."
        ]

        for i in range(limit):
            fake_reviews.append({
                "id": f"{business_id}_review_{i}",
                "rating": random.randint(1, 5),
                "text": random.choice(sample_texts),
                "time_created": (datetime.now() - timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d"),
                "user_name": f"User {i}",
                "user_image": ""
            })

        return pd.DataFrame(fake_reviews)

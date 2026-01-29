# trend_detector.py
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
from typing import List, Dict
import re
import nltk
from nltk.corpus import stopwords

# Download NLTK data
try:
    nltk.data.find('tokenizers/punkt')
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('punkt')
    nltk.download('stopwords')

logger = logging.getLogger(__name__)

class TrendDetector:
    def __init__(self):
        self.stop_words = set(stopwords.words('english'))

    # ------------------------------------------------------------
    # MAIN METHOD: Detect Trending Products
    # ------------------------------------------------------------
    def detect_trending_products(self, business_data, social_data, reviews_data=None):

        logger.info("Detecting trending products...")

        all_products = []

        # 1. Extract from business categories
        if business_data is not None and not business_data.empty:
            all_products.extend(self._extract_from_businesses(business_data))

        # 2. Extract from social media
        if social_data is not None and not social_data.empty:
            all_products.extend(self._extract_from_social(social_data))

        # 3. Extract from reviews
        if reviews_data is not None and not reviews_data.empty:
            all_products.extend(self._extract_from_reviews(reviews_data))

        if not all_products:
            logger.warning("No products extracted from any source.")
            return pd.DataFrame()

        return self._calculate_trend_scores(all_products)

    # ----------------------------------------------------------
    # EXTRACTORS
    # ----------------------------------------------------------
    def _extract_from_businesses(self, business_data):

        products = []

        for _, b in business_data.iterrows():

            # From categories
            categories = b.get("categories", "")
            if isinstance(categories, str):
                for cat in categories.split(","):
                    cat = cat.strip().lower()
                    if len(cat) > 2:
                        products.append({
                            "product": cat,
                            "source": "business_category",
                            "rating": b.get("rating", 0),
                            "review_count": b.get("review_count", 0),
                            "timestamp": datetime.now()
                        })

            # From business name
            name = str(b.get("name", "")).lower()
            for p in self._identify_products_in_text(name):
                products.append({
                    "product": p,
                    "source": "business_name",
                    "rating": b.get("rating", 0),
                    "review_count": b.get("review_count", 0),
                    "timestamp": datetime.now()
                })

        return products

    def _extract_from_social(self, social_data):

        products = []
        for _, post in social_data.iterrows():

            text = str(post.get("text", "")).lower()
            products_found = self._identify_products_in_text(text)

            for p in products_found:
                products.append({
                    "product": p,
                    "source": post.get("source", "social"),
                    "engagement": post.get("likes", 0) + post.get("retweets", 0),
                    "timestamp": post.get("created_at", datetime.now())
                })

        return products

    def _extract_from_reviews(self, reviews_data):

        products = []
        for _, r in reviews_data.iterrows():

            text = str(r.get("text", "")).lower()
            products_found = self._identify_products_in_text(text)

            for p in products_found:
                products.append({
                    "product": p,
                    "source": "review",
                    "rating": r.get("rating", 0),
                    "timestamp": r.get("time_created", datetime.now())
                })

        return products

    # ----------------------------------------------------------
    # NLP PRODUCT IDENTIFIER
    # ----------------------------------------------------------
    def _identify_products_in_text(self, text):

        patterns = {
            'coffee': r'\b(coffee|espresso|latte|cappuccino)\b',
            'food': r'\b(pizza|burger|sushi|taco|ramen|sandwich)\b',
            'beauty': r'\b(haircut|salon|spa|massage|nails)\b',
            'fitness': r'\b(yoga|gym|fitness)\b',
            'services': r'\b(cleaning|laundry|plumbing|electrician)\b',
            'auto': r'\b(car wash|oil change|repair|mechanic)\b',
        }

        found = []
        for product, pat in patterns.items():
            if re.search(pat, text):
                found.append(product)

        return list(set(found))

    # ----------------------------------------------------------
    # TREND SCORE CALCULATION
    # ----------------------------------------------------------
    def _calculate_trend_scores(self, products):

        df = pd.DataFrame(products)

        # Fill missing columns safely
        df["rating"] = df.get("rating", 0).fillna(0)
        df["review_count"] = df.get("review_count", 0).fillna(0)
        df["engagement"] = df.get("engagement", 0).fillna(0)

        grouped = df.groupby("product").agg({
            "rating": "mean",
            "review_count": "sum",
            "engagement": "sum",
            "source": lambda x: list(x),
            "timestamp": "max"
        }).reset_index()

        # Frequency
        freq = df["product"].value_counts()
        grouped["mention_count"] = grouped["product"].map(freq)

        # Recency score
        grouped["timestamp"] = pd.to_datetime(grouped["timestamp"])
        latest = grouped["timestamp"].max()
        grouped["recency_score"] = 1 / (1 + abs((grouped["timestamp"] - latest).dt.total_seconds()) / 86400)

        # Source diversity
        grouped["source_diversity"] = grouped["source"].apply(lambda x: len(set(x)) / 4)

        # Weighted trend score
        weights = {
            "mention_count": 0.3,
            "recency_score": 0.25,
            "engagement": 0.2,
            "rating": 0.15,
            "source_diversity": 0.1
        }

        final_score = 0
        for col, w in weights.items():

            max_val = grouped[col].max() or 1
            grouped[f"{col}_norm"] = grouped[col] / max_val
            final_score += grouped[f"{col}_norm"] * w

        grouped["trend_score"] = (final_score * 100).round(2)

        # ---------------------------------------------------
        # FIX qcut ERROR: All scores identical
        # ---------------------------------------------------
        if grouped["trend_score"].nunique() <= 1:
            grouped["trend_category"] = "Medium"
        else:
            grouped["trend_category"] = pd.qcut(
                grouped["trend_score"],
                q=4,
                labels=["Low", "Medium", "High", "Very High"],
                duplicates="drop"
            )

        # Final columns
        result = grouped.sort_values("trend_score", ascending=False)

        return result[[
            "product",
            "trend_score",
            "trend_category",
            "mention_count",
            "rating",
            "engagement",
            "source_diversity"
        ]]

# config.py
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv('api_keys.env')

# Project paths
BASE_DIR = Path(__file__).parent.absolute()
DATA_DIR = BASE_DIR / 'data'
CACHE_DIR = DATA_DIR / 'cache'
RESULTS_DIR = DATA_DIR / 'results'

# Create directories
for directory in [DATA_DIR, CACHE_DIR, RESULTS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# API Keys (loaded from environment)
API_KEYS = {
    'yelp': os.getenv('YELP_API_KEY'),
    'twitter_bearer': os.getenv('TWITTER_BEARER_TOKEN'),
    'twitter_api_key': os.getenv('TWITTER_API_KEY'),
    'twitter_api_secret': os.getenv('TWITTER_API_SECRET'),
    'twitter_access_token': os.getenv('TWITTER_ACCESS_TOKEN'),
    'twitter_access_secret': os.getenv('TWITTER_ACCESS_SECRET'),
    'google_api': os.getenv('GOOGLE_API_KEY'),
    'google_cse_id': os.getenv('GOOGLE_CSE_ID'),
    'reddit_client_id': os.getenv('REDDIT_CLIENT_ID'),
    'reddit_client_secret': os.getenv('REDDIT_CLIENT_SECRET'),
    'reddit_user_agent': os.getenv('REDDIT_USER_AGENT', 'BusinessTrendAnalyzer/1.0'),
}

# API Endpoints
API_ENDPOINTS = {
    'yelp_search': 'https://api.yelp.com/v3/businesses/search',
    'yelp_business': 'https://api.yelp.com/v3/businesses/',
    'yelp_reviews': 'https://api.yelp.com/v3/businesses/{id}/reviews',
    'twitter_search': 'https://api.twitter.com/2/tweets/search/recent',
    'google_custom_search': 'https://www.googleapis.com/customsearch/v1',
}

# Application settings
CACHE_EXPIRY = 3600  # 1 hour in seconds
MAX_RESULTS = 100
LOCATION_DEFAULT = "New York, NY"
RADIUS_METERS = 5000  # 5km radius

# Logging configuration
LOGGING_CONFIG = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'standard': {
            'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'standard',
            'level': 'INFO',
        },
        'file': {
            'class': 'logging.FileHandler',
            'filename': BASE_DIR / 'app.log',
            'formatter': 'standard',
            'level': 'DEBUG',
        },
    },
    'loggers': {
        '': {
            'handlers': ['console', 'file'],
            'level': 'DEBUG',
            'propagate': True
        }
    }
}
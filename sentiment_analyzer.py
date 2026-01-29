# sentiment_analyzer.py
import pandas as pd
import numpy as np
from typing import Dict, List
import logging
from datetime import datetime
import re
from collections import Counter, defaultdict
from textblob import TextBlob
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import nltk
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.corpus import stopwords

# ---------------------------
# REMOVE TORCH / TRANSFORMERS
# Safe import: never loads torch.dll
# ---------------------------
try:
    from transformers import pipeline
except Exception:
    pipeline = None

logger = logging.getLogger(__name__)

# Download NLTK data
# Download NLTK data
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')

try:
    nltk.data.find('tokenizers/punkt_tab')
except LookupError:
    nltk.download('punkt_tab')

try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords')



class SentimentAnalyzer:
    def __init__(self):
        self.vader = SentimentIntensityAnalyzer()

        # ---------------------------
        # REMOVE ALL TORCH / BERT MODELS
        # ---------------------------
        if pipeline is None:
            self.bert_sentiment = None
        else:
            try:
                self.bert_sentiment = pipeline(
                    "sentiment-analysis",
                    model="distilbert-base-uncased-finetuned-sst-2-english"
                )
            except Exception:
                logger.warning("BERT model unavailable → Using VADER only")
                self.bert_sentiment = None

        # Custom lexicon
        self.custom_lexicon = {
            'affordable': 0.5, 'expensive': -0.5, 'overpriced': -0.7,
            'worth it': 0.7, 'rip off': -0.9, 'scam': -0.9,
            'great service': 0.8, 'poor service': -0.8,
            'professional': 0.6, 'unprofessional': -0.6,
            'friendly': 0.5, 'rude': -0.7,
            'clean': 0.4, 'dirty': -0.6,
            'fast': 0.4, 'slow': -0.4,
            'recommend': 0.6, 'avoid': -0.7,
            'excellent': 0.8, 'terrible': -0.8,
            'amazing': 0.7, 'awful': -0.7
        }

        # Aspect keywords
        self.aspect_keywords = {
            'service': ['service', 'staff', 'employee', 'help', 'assistance'],
            'quality': ['quality', 'product', 'item', 'food', 'drink', 'material'],
            'price': ['price', 'cost', 'expensive', 'cheap', 'affordable', 'value'],
            'ambience': ['ambience', 'atmosphere', 'environment', 'decor', 'music'],
            'location': ['location', 'parking', 'access', 'neighborhood', 'area'],
            'wait_time': ['wait', 'line', 'queue', 'busy', 'crowded', 'reservation']
        }

    def analyze_sentiment(self, text_data: pd.DataFrame, product: str = None) -> Dict:
        if text_data.empty or 'text' not in text_data.columns:
            logger.warning("No text data provided")
            return self._empty_sentiment_result()

        if product and 'product' in text_data.columns:
            text_data = text_data[text_data['product'] == product]

        if text_data.empty:
            return self._empty_sentiment_result()

        sentiments = []
        aspects_found = defaultdict(list)

        for idx, row in text_data.iterrows():
            text = str(row['text'])
            if len(text.strip()) < 3:
                continue

            sentiment_scores = self._get_sentiment_scores(text)
            aspects = self._extract_aspects(text)
            key_phrases = self._extract_key_phrases(text)

            sentiment_entry = {
                'text_id': idx,
                'text_preview': text[:200],
                'sentiment_scores': sentiment_scores,
                'overall_sentiment': self._classify_sentiment(sentiment_scores['compound']),
                'aspects': aspects,
                'key_phrases': key_phrases,
                'source': row.get('source', 'unknown'),
                'timestamp': row.get('timestamp', datetime.now())
            }

            if 'rating' in row:
                sentiment_entry['rating'] = row['rating']

            sentiments.append(sentiment_entry)

            for aspect in aspects:
                aspects_found[aspect].append(sentiment_scores['compound'])

        if not sentiments:
            return self._empty_sentiment_result()

        sentiment_values = [s['sentiment_scores']['compound'] for s in sentiments]

        return {
            'total_texts_analyzed': len(sentiments),
            'overall_sentiment_score': float(np.mean(sentiment_values)),
            'sentiment_distribution': self._calculate_distribution(sentiment_values),
            'aspect_sentiments': self._aggregate_aspect_sentiments(aspects_found),
            'sentiment_trend': self._analyze_sentiment_trend(sentiments),
            'key_insights': self._extract_key_insights(sentiments),
            'recommendations': self._generate_sentiment_recommendations(sentiments),
            'detailed_analysis': sentiments[:50]
        }

    def _get_sentiment_scores(self, text: str) -> Dict:
        vader_scores = self.vader.polarity_scores(text)

        blob = TextBlob(text)
        blob_polarity = blob.sentiment.polarity
        blob_subjectivity = blob.sentiment.subjectivity

        custom_adjustment = 0
        for word, score in self.custom_lexicon.items():
            if word in text.lower():
                custom_adjustment += score * 0.1

        # --------------------------
        # SAFE: BERT score disabled if unavailable
        # --------------------------
        bert_score = 0
        if self.bert_sentiment:
            try:
                bert_result = self.bert_sentiment(text[:512])[0]
                bert_score = bert_result['score'] if bert_result['label'] == 'POSITIVE' else -bert_result['score']
            except:
                bert_score = 0

        combined_compound = (
            vader_scores['compound'] * 0.4 +
            blob_polarity * 0.3 +
            bert_score * 0.2 +
            custom_adjustment * 0.1
        )

        combined_compound = max(-1, min(1, combined_compound))

        return {
            'vader_compound': vader_scores['compound'],
            'textblob_polarity': blob_polarity,
            'textblob_subjectivity': blob_subjectivity,
            'bert_score': bert_score,
            'custom_adjustment': custom_adjustment,
            'compound': combined_compound
        }

    def _extract_aspects(self, text: str) -> List[str]:
        text_lower = text.lower()
        return [aspect for aspect, keywords in self.aspect_keywords.items() if any(k in text_lower for k in keywords)]

    def _extract_key_phrases(self, text: str) -> List[str]:
        sentences = sent_tokenize(text)
        sentiment_words = list(self.custom_lexicon.keys())

        results = []
        for sentence in sentences:
            s_lower = sentence.lower()
            if any(word in s_lower for word in sentiment_words):
                clean = re.sub(r'\s+', ' ', sentence.strip())
                if 10 < len(clean) < 150:
                    results.append(clean)

        return results[:5]

    def _classify_sentiment(self, score: float) -> Dict:
        if score >= 0.5: return {'category': "Very Positive", 'emoji': "😊", 'score': score}
        if score >= 0.1: return {'category': "Positive", 'emoji': "🙂", 'score': score}
        if score >= -0.1: return {'category': "Neutral", 'emoji': "😐", 'score': score}
        if score >= -0.5: return {'category': "Negative", 'emoji': "😞", 'score': score}
        return {'category': "Very Negative", 'emoji': "😠", 'score': score}

    def _calculate_distribution(self, vals: List[float]) -> Dict:
        if not vals: return {}
        return {
            'very_positive': sum(1 for v in vals if v >= 0.5),
            'positive': sum(1 for v in vals if 0.1 <= v < 0.5),
            'neutral': sum(1 for v in vals if -0.1 <= v < 0.1),
            'negative': sum(1 for v in vals if -0.5 <= v < -0.1),
            'very_negative': sum(1 for v in vals if v < -0.5)
        }

    def _aggregate_aspect_sentiments(self, aspects_found) -> List[Dict]:
        output = []
        for aspect, scores in aspects_found.items():
            if scores:
                avg = np.mean(scores)
                output.append({
                    'aspect': aspect,
                    'mention_count': len(scores),
                    'average_sentiment': float(avg),
                    'sentiment_category': self._classify_sentiment(avg)['category']
                })
        return sorted(output, key=lambda x: x['mention_count'], reverse=True)

    def _analyze_sentiment_trend(self, sentiments):
        return {'trend': 'Not Implemented', 'confidence': 0}

    def _extract_key_insights(self, sentiments):
        return []

    def _generate_sentiment_recommendations(self, sentiments):
        return []

    def _empty_sentiment_result(self):
        return {
            'total_texts_analyzed': 0,
            'overall_sentiment_score': 0,
            'sentiment_distribution': {},
            'aspect_sentiments': [],
            'sentiment_trend': {'trend': 'No data', 'confidence': 0},
            'key_insights': [],
            'recommendations': [{
                'priority': 'Low',
                'aspect': 'Data',
                'action': 'Collect more customer feedback',
                'reason': 'Not enough data'
            }]
        }

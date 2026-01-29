# price_comparator.py
import pandas as pd
import numpy as np
from typing import Dict, List, Optional
import logging
from datetime import datetime
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
import json

logger = logging.getLogger(__name__)

class PriceComparator:
    def __init__(self):
        self.scaler = StandardScaler()
    
    def analyze_prices(self, prices_data: pd.DataFrame) -> Dict:
        """
        Analyze and compare prices for products/services
        
        Args:
            prices_data: DataFrame with price information
        
        Returns:
            Dictionary with price analysis
        """
        if prices_data.empty:
            return {}
        
        logger.info(f"Analyzing prices for {len(prices_data)} products")
        
        analysis = {
            'summary': self._get_price_summary(prices_data),
            'price_segments': self._segment_prices(prices_data),
            'competitor_analysis': self._analyze_competitors(prices_data),
            'price_recommendations': self._generate_recommendations(prices_data)
        }
        
        return analysis
    
    def _get_price_summary(self, prices_data: pd.DataFrame) -> Dict:
        """Calculate price statistics"""
        if 'price' not in prices_data.columns:
            return {}
        
        prices = prices_data['price'].dropna()
        
        if len(prices) == 0:
            return {}
        
        summary = {
            'count': len(prices),
            'mean': float(prices.mean()),
            'median': float(prices.median()),
            'min': float(prices.min()),
            'max': float(prices.max()),
            'std': float(prices.std()),
            'q1': float(prices.quantile(0.25)),
            'q3': float(prices.quantile(0.75)),
            'iqr': float(prices.quantile(0.75) - prices.quantile(0.25))
        }
        
        # Price range categories
        if summary['max'] > 0:
            summary['price_range'] = summary['max'] - summary['min']
            summary['price_variation'] = (summary['std'] / summary['mean']) * 100 if summary['mean'] > 0 else 0
        
        return summary
    
    def _segment_prices(self, prices_data: pd.DataFrame) -> Dict:
        """Segment prices into budget, mid-range, premium"""
        if len(prices_data) < 3 or 'price' not in prices_data.columns:
            return {}
        
        prices = prices_data['price'].values.reshape(-1, 1)
        
        # Use K-means clustering for price segmentation
        n_clusters = min(3, len(prices))
        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        
        try:
            clusters = kmeans.fit_predict(prices)
            prices_data = prices_data.copy()
            prices_data['price_segment'] = clusters
            
            # Sort clusters by mean price
            segment_stats = []
            for cluster_id in range(n_clusters):
                cluster_data = prices_data[prices_data['price_segment'] == cluster_id]
                segment_stats.append({
                    'segment_id': cluster_id,
                    'mean_price': float(cluster_data['price'].mean()),
                    'min_price': float(cluster_data['price'].min()),
                    'max_price': float(cluster_data['price'].max()),
                    'count': len(cluster_data),
                    'businesses': cluster_data['business_name'].tolist() if 'business_name' in cluster_data.columns else []
                })
            
            # Sort segments by price
            segment_stats.sort(key=lambda x: x['mean_price'])
            
            # Label segments
            labels = ['Budget', 'Mid-Range', 'Premium'][:n_clusters]
            for i, stat in enumerate(segment_stats):
                stat['label'] = labels[i]
            
            return {'segments': segment_stats, 'cluster_centers': kmeans.cluster_centers_.flatten().tolist()}
            
        except Exception as e:
            logger.error(f"Price segmentation error: {e}")
            
            # Fallback: Use quantile-based segmentation
            prices_list = prices.flatten().tolist()
            if len(prices_list) >= 3:
                q1 = np.percentile(prices_list, 33)
                q2 = np.percentile(prices_list, 66)
                
                segments = {
                    'Budget': {'range': (min(prices_list), q1)},
                    'Mid-Range': {'range': (q1, q2)},
                    'Premium': {'range': (q2, max(prices_list))}
                }
                
                # Count businesses in each segment
                for segment, range_info in segments.items():
                    low, high = range_info['range']
                    count = sum(1 for p in prices_list if low <= p <= high)
                    range_info['count'] = count
                
                return {'quantile_segments': segments}
            
            return {}
    
    def _analyze_competitors(self, prices_data: pd.DataFrame) -> Dict:
        """Analyze competitor landscape"""
        if prices_data.empty:
            return {}
        
        analysis = {}
        
        # Competitor count
        if 'business_name' in prices_data.columns:
            unique_competitors = prices_data['business_name'].nunique()
            analysis['competitor_count'] = int(unique_competitors)
        
        # Price distribution by source
        if 'source' in prices_data.columns:
            source_stats = {}
            for source in prices_data['source'].unique():
                source_prices = prices_data[prices_data['source'] == source]['price']
                if len(source_prices) > 0:
                    source_stats[source] = {
                        'count': len(source_prices),
                        'mean': float(source_prices.mean()),
                        'min': float(source_prices.min()),
                        'max': float(source_prices.max())
                    }
            analysis['source_comparison'] = source_stats
        
        # Rating vs Price correlation
        if 'rating' in prices_data.columns and 'price' in prices_data.columns:
            correlation = prices_data[['rating', 'price']].corr().iloc[0,1]
            analysis['rating_price_correlation'] = float(correlation)
            
            # Value analysis (rating per dollar)
            prices_data['value_score'] = prices_data['rating'] / prices_data['price']
            best_value = prices_data.nlargest(3, 'value_score')
            analysis['best_value'] = best_value[['business_name', 'price', 'rating', 'value_score']].to_dict('records')
        
        # Market positioning
        if 'price' in prices_data.columns:
            prices = prices_data['price'].values
            mean_price = np.mean(prices)
            std_price = np.std(prices)
            
            analysis['market_positioning'] = {
                'average_market_price': float(mean_price),
                'price_volatility': float(std_price),
                'coefficient_of_variation': float(std_price / mean_price) if mean_price > 0 else 0
            }
        
        return analysis
    
    def _generate_recommendations(self, prices_data: pd.DataFrame) -> List[Dict]:
        """Generate pricing recommendations"""
        recommendations = []
        
        if prices_data.empty:
            return recommendations
        
        # 1. Market gap analysis
        if 'price' in prices_data.columns and 'rating' in prices_data.columns:
            # Find gaps in the market
            prices_data['value_ratio'] = prices_data['rating'] / prices_data['price']
            
            # Identify underserved segments
            high_price_high_rating = prices_data[
                (prices_data['price'] > prices_data['price'].median()) &
                (prices_data['rating'] > 4.0)
            ]
            
            low_price_high_rating = prices_data[
                (prices_data['price'] < prices_data['price'].median()) &
                (prices_data['rating'] > 4.0)
            ]
            
            if len(high_price_high_rating) > len(low_price_high_rating) * 2:
                recommendations.append({
                    'type': 'market_gap',
                    'title': 'Opportunity in Budget Segment',
                    'description': 'Few businesses offer high quality at lower prices',
                    'suggested_action': 'Consider entering with competitive pricing and high quality',
                    'priority': 'High'
                })
        
        # 2. Price positioning recommendation
        price_summary = self._get_price_summary(prices_data)
        if price_summary:
            median_price = price_summary['median']
            iqr = price_summary['iqr']
            
            if iqr > median_price * 0.5:  # High price variation
                recommendations.append({
                    'type': 'price_positioning',
                    'title': 'Consider Competitive Pricing',
                    'description': f'Prices vary significantly (${price_summary["min"]:.2f} - ${price_summary["max"]:.2f})',
                    'suggested_price_range': f'${median_price - iqr/2:.2f} - ${median_price + iqr/2:.2f}',
                    'priority': 'Medium'
                })
            else:
                recommendations.append({
                    'type': 'price_positioning',
                    'title': 'Market Has Stable Pricing',
                    'description': 'Prices are relatively uniform. Focus on differentiation.',
                    'suggested_price_range': f'${median_price * 0.9:.2f} - ${median_price * 1.1:.2f}',
                    'priority': 'Low'
                })
        
        # 3. Competitor weakness analysis
        if 'rating' in prices_data.columns:
            low_rated_expensive = prices_data[
                (prices_data['rating'] < 3.0) &
                (prices_data['price'] > prices_data['price'].median())
            ]
            
            if not low_rated_expensive.empty:
                recommendations.append({
                    'type': 'competitor_weakness',
                    'title': 'Competitors with Poor Value',
                    'description': f'{len(low_rated_expensive)} competitors charge premium prices but have low ratings',
                    'suggested_action': 'Offer better value at similar or lower prices',
                    'priority': 'High'
                })
        
        return recommendations
    
    def create_price_report(self, product: str, prices_data: pd.DataFrame) -> Dict:
        """Create comprehensive price report for a product"""
        analysis = self.analyze_prices(prices_data)
        
        report = {
            'product': product,
            'generated_at': datetime.now().isoformat(),
            'data_summary': {
                'total_listings': len(prices_data),
                'unique_businesses': prices_data['business_name'].nunique() if 'business_name' in prices_data.columns else 0,
                'data_sources': prices_data['source'].unique().tolist() if 'source' in prices_data.columns else []
            },
            'price_analysis': analysis.get('summary', {}),
            'market_segments': analysis.get('price_segments', {}),
            'competitor_landscape': analysis.get('competitor_analysis', {}),
            'recommendations': analysis.get('price_recommendations', []),
            'raw_data_preview': prices_data.head(10).to_dict('records') if not prices_data.empty else []
        }
        
        return report
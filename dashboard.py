# dashboard.py
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import json
from pathlib import Path
import sys
import os

# Add parent directory to path
sys.path.append(str(Path(__file__).parent))

from data_collector import DataCollector
from trend_detector import TrendDetector
from price_comparator import PriceComparator
from sentiment_analyzer import SentimentAnalyzer
from config import RESULTS_DIR

class TrendingProductsDashboard:
    def __init__(self):
        self.data_collector = DataCollector()
        self.trend_detector = TrendDetector()
        self.price_comparator = PriceComparator()
        self.sentiment_analyzer = SentimentAnalyzer()
        
        # Page configuration
        st.set_page_config(
            page_title="Trending Products Analyzer",
            page_icon="📊",
            layout="wide",
            initial_sidebar_state="expanded"
        )
        
        # Custom CSS
        self._load_custom_css()
    
    def _load_custom_css(self):
        """Load custom CSS styles"""
        st.markdown("""
        <style>
        .main-header {
            font-size: 2.5rem;
            color: #1E3A8A;
            text-align: center;
            margin-bottom: 2rem;
        }
        .sub-header {
            font-size: 1.5rem;
            color: #3B82F6;
            margin-top: 1.5rem;
            margin-bottom: 1rem;
        }
        .metric-card {
            background-color: #F3F4F6;
            padding: 1rem;
            border-radius: 0.5rem;
            border-left: 4px solid #3B82F6;
        }
        .trend-high {
            color: #10B981;
            font-weight: bold;
        }
        .trend-medium {
            color: #F59E0B;
            font-weight: bold;
        }
        .trend-low {
            color: #EF4444;
            font-weight: bold;
        }
        .insight-box {
            background-color: #EFF6FF;
            padding: 1rem;
            border-radius: 0.5rem;
            border: 1px solid #93C5FD;
            margin-bottom: 1rem;
        }
        </style>
        """, unsafe_allow_html=True)
    
    def run(self):
        """Run the Streamlit dashboard"""
        # Header
        st.markdown('<h1 class="main-header">🚀 Trending Products Analyzer</h1>', unsafe_allow_html=True)
        st.markdown("""
        <p style="text-align: center; color: #6B7280; font-size: 1.1rem;">
        Discover what's trending in your area. Get insights on products, prices, and customer sentiment.
        </p>
        """, unsafe_allow_html=True)
        
        # Sidebar
        with st.sidebar:
            st.markdown("### 📍 Location Settings")
            
            location = st.text_input(
                "Enter Location",
                value="New York, NY",
                help="City, state, or zip code"
            )
            
            business_category = st.selectbox(
                "Business Category",
                ["All", "Restaurants", "Retail", "Services", "Food & Beverage", 
                 "Health & Beauty", "Home Services", "Automotive", "Education"],
                help="Filter by business category"
            )
            
            st.markdown("---")
            st.markdown("### ⚙️ Analysis Options")
            
            analyze_trends = st.checkbox("Trend Detection", True)
            analyze_prices = st.checkbox("Price Comparison", True)
            analyze_sentiment = st.checkbox("Sentiment Analysis", True)
            
            max_results = st.slider(
                "Maximum Results",
                min_value=10,
                max_value=100,
                value=50,
                help="Number of businesses to analyze"
            )
            
            st.markdown("---")
            
            if st.button("🔍 Start Analysis", type="primary", use_container_width=True):
                st.session_state['run_analysis'] = True
                st.session_state['location'] = location
                st.session_state['category'] = business_category
            
            st.markdown("---")
            st.markdown("#### 📊 Sample Data")
            
            if st.button("Load Sample Report", use_container_width=True):
                self._load_sample_report()
        
        # Main content
        if st.session_state.get('run_analysis', False):
            self._run_analysis(
                location=st.session_state['location'],
                category=st.session_state['category'],
                analyze_trends=analyze_trends,
                analyze_prices=analyze_prices,
                analyze_sentiment=analyze_sentiment,
                max_results=max_results
            )
        else:
            self._show_landing_page()
    
    def _run_analysis(self, location: str, category: str, **kwargs):
        """Run complete analysis and display results"""
        with st.spinner(f"🔍 Analyzing trends in {location}..."):
            # Step 1: Collect data
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            status_text.text("Step 1/4: Collecting business data...")
            business_data = self.data_collector.get_yelp_businesses(
                location=location,
                categories=category if category != "All" else None,
                limit=kwargs['max_results']
            )
            progress_bar.progress(25)
            
            if business_data.empty:
                st.error("❌ No businesses found in this location. Try a different location.")
                return
            
            status_text.text("Step 2/4: Collecting social media trends...")
            social_data = self.data_collector.get_twitter_trends(location)
            google_trends = self.data_collector.get_google_trends(location)
            social_data = pd.concat([social_data, google_trends], ignore_index=True)
            progress_bar.progress(50)
            
            status_text.text("Step 3/4: Analyzing reviews...")
            reviews_data = pd.DataFrame()
            for business_id in business_data['id'].head(5):  # Limit to 5 businesses
                reviews = self.data_collector.get_yelp_reviews(business_id)
                reviews['business_id'] = business_id
                reviews_data = pd.concat([reviews_data, reviews], ignore_index=True)
            progress_bar.progress(75)
            
            # Step 4: Run analyses
            status_text.text("Step 4/4: Generating insights...")
            results = {}
            
            if kwargs['analyze_trends']:
                results['trends'] = self.trend_detector.detect_trending_products(
                    business_data, social_data, reviews_data
                )
            
            if kwargs['analyze_prices'] and not business_data.empty:
                # Analyze prices for top 3 trending products
                if 'trends' in results and not results['trends'].empty:
                    top_products = results['trends'].head(3)['product'].tolist()
                    price_analyses = {}
                    for product in top_products:
                        prices = self.data_collector.scrape_local_prices(product, location)
                        if not prices.empty:
                            price_analyses[product] = self.price_comparator.analyze_prices(prices)
                    results['prices'] = price_analyses
            
            if kwargs['analyze_sentiment'] and not reviews_data.empty:
                results['sentiment'] = self.sentiment_analyzer.analyze_sentiment(reviews_data)
            
            progress_bar.progress(100)
            status_text.text("Analysis complete!")
            
            # Save results
            self._save_results(location, results)
            
            # Display results
            self._display_results(location, business_data, results)
    
    def _display_results(self, location: str, business_data: pd.DataFrame, results: dict):
        """Display analysis results"""
        st.success(f"✅ Analysis complete for {location}")
        
        # Key metrics
        st.markdown('<h2 class="sub-header">📈 Key Metrics</h2>', unsafe_allow_html=True)
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                label="Businesses Analyzed",
                value=len(business_data),
                delta=f"{len(business_data)} found"
            )
        
        with col2:
            if 'trends' in results:
                high_trends = len(results['trends'][results['trends']['trend_category'] == 'High'])
                st.metric(
                    label="High-Trend Products",
                    value=high_trends,
                    delta="🔥 Trending"
                )
        
        with col3:
            if business_data['rating'].mean() > 0:
                st.metric(
                    label="Avg Rating",
                    value=f"{business_data['rating'].mean():.1f} ⭐",
                    delta=f"Based on {int(business_data['review_count'].sum()):,} reviews"
                )
        
        with col4:
            if 'sentiment' in results:
                sentiment_score = results['sentiment']['overall_sentiment_score']
                sentiment_emoji = "😊" if sentiment_score > 0 else "😐" if sentiment_score == 0 else "😞"
                st.metric(
                    label="Customer Sentiment",
                    value=f"{sentiment_score:.2f} {sentiment_emoji}",
                    delta="Positive" if sentiment_score > 0.1 else "Neutral" if sentiment_score > -0.1 else "Negative"
                )
        
        # Tabs for different analyses
        tab1, tab2, tab3, tab4 = st.tabs(["📊 Trends", "💰 Prices", "😊 Sentiment", "📍 Map"])
        
        with tab1:
            self._display_trends(results.get('trends'))
        
        with tab2:
            self._display_prices(results.get('prices', {}))
        
        with tab3:
            self._display_sentiment(results.get('sentiment', {}))
        
        with tab4:
            self._display_map(business_data, results.get('trends'))
        
        # Recommendations section
        st.markdown("---")
        self._display_recommendations(results)
        
        # Export options
        st.markdown("---")
        self._display_export_options(location, results)
    
    def _display_trends(self, trends_data: pd.DataFrame):
        """Display trending products"""
        if trends_data is None or trends_data.empty:
            st.info("No trend data available. Enable trend analysis in settings.")
            return
        
        st.markdown("### 🔥 Top Trending Products/Services")
        
        # Display top 10 trends
        top_trends = trends_data.head(10)
        
        for idx, row in top_trends.iterrows():
            trend_score = row['trend_score']
            category = row['trend_category']
            
            if category == 'High':
                color_class = 'trend-high'
                emoji = '🔥'
            elif category == 'Medium':
                color_class = 'trend-medium'
                emoji = '📈'
            else:
                color_class = 'trend-low'
                emoji = '📉'
            
            col1, col2, col3 = st.columns([3, 1, 1])
            
            with col1:
                st.markdown(f"**{emoji} {row['product'].title()}**")
            
            with col2:
                st.markdown(f'<span class="{color_class}">{trend_score:.1f}/100</span>', unsafe_allow_html=True)
            
            with col3:
                st.markdown(f'<span class="{color_class}">{category}</span>', unsafe_allow_html=True)
            
            # Progress bar for trend score
            st.progress(trend_score / 100)
        
        # Trend chart
        if len(trends_data) > 1:
            st.markdown("### 📈 Trend Distribution")
            
            fig = px.bar(
                trends_data.head(15),
                x='product',
                y='trend_score',
                color='trend_category',
                color_discrete_map={
                    'High': '#10B981',
                    'Medium': '#F59E0B',
                    'Low': '#EF4444'
                },
                title="Top 15 Trending Products"
            )
            fig.update_layout(xaxis_title="Product", yaxis_title="Trend Score")
            st.plotly_chart(fig, use_container_width=True)
    
    def _display_prices(self, price_analyses: dict):
        """Display price comparison results"""
        if not price_analyses:
            st.info("No price data available. Enable price analysis in settings.")
            return
        
        st.markdown("### 💰 Price Comparison & Competitor Analysis")
        
        for product, analysis in price_analyses.items():
            with st.expander(f"**{product.title()}** Price Analysis"):
                
                if 'summary' in analysis:
                    summary = analysis['summary']
                    col1, col2, col3, col4 = st.columns(4)
                    
                    with col1:
                        st.metric("Avg Price", f"${summary['mean']:.2f}")
                    
                    with col2:
                        st.metric("Price Range", f"${summary['min']:.2f}-${summary['max']:.2f}")
                    
                    with col3:
                        st.metric("Competitors", summary['count'])
                    
                    with col4:
                        if 'price_variation' in summary:
                            st.metric("Price Variation", f"{summary['price_variation']:.1f}%")
                
                # Market segments
                if 'price_segments' in analysis and 'segments' in analysis['price_segments']:
                    st.markdown("#### 🏷️ Market Segments")
                    
                    segments = analysis['price_segments']['segments']
                    for segment in segments:
                        st.markdown(f"""
                        **{segment['label']}** (${segment['mean_price']:.2f})
                        - Range: ${segment['min_price']:.2f} - ${segment['max_price']:.2f}
                        - {segment['count']} competitors
                        """)
                
                # Recommendations
                if 'price_recommendations' in analysis:
                    st.markdown("#### 💡 Pricing Recommendations")
                    
                    for rec in analysis['price_recommendations']:
                        priority_color = {
                            'High': '🔴',
                            'Medium': '🟡',
                            'Low': '🟢'
                        }.get(rec.get('priority', 'Medium'), '🟡')
                        
                        st.info(f"{priority_color} **{rec.get('title', '')}**\n\n{rec.get('description', '')}")
    
    def _display_sentiment(self, sentiment_analysis: dict):
        """Display sentiment analysis results"""
        if not sentiment_analysis or sentiment_analysis.get('total_texts_analyzed', 0) == 0:
            st.info("No sentiment data available. Enable sentiment analysis in settings.")
            return
        
        st.markdown("### 😊 Customer Sentiment Analysis")
        
        # Overall sentiment
        overall_score = sentiment_analysis.get('overall_sentiment_score', 0)
        sentiment_category = "Positive" if overall_score > 0.1 else "Neutral" if overall_score > -0.1 else "Negative"
        sentiment_emoji = "😊" if overall_score > 0.1 else "😐" if overall_score > -0.1 else "😞"
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric(
                "Overall Sentiment",
                f"{overall_score:.2f} {sentiment_emoji}",
                sentiment_category
            )
        
        with col2:
            st.metric(
                "Texts Analyzed",
                sentiment_analysis.get('total_texts_analyzed', 0)
            )
        
        with col3:
            if 'sentiment_trend' in sentiment_analysis:
                trend = sentiment_analysis['sentiment_trend'].get('trend', 'Unknown')
                st.metric("Trend", trend)
        
        # Sentiment distribution chart
        if 'sentiment_distribution' in sentiment_analysis:
            dist = sentiment_analysis['sentiment_distribution']
            
            if dist:
                fig = go.Figure(data=[
                    go.Bar(
                        x=['Very Positive', 'Positive', 'Neutral', 'Negative', 'Very Negative'],
                        y=[
                            dist.get('very_positive', 0),
                            dist.get('positive', 0),
                            dist.get('neutral', 0),
                            dist.get('negative', 0),
                            dist.get('very_negative', 0)
                        ],
                        marker_color=['#10B981', '#34D399', '#9CA3AF', '#F87171', '#DC2626']
                    )
                ])
                
                fig.update_layout(
                    title="Sentiment Distribution",
                    xaxis_title="Sentiment Category",
                    yaxis_title="Percentage",
                    yaxis=dict(ticksuffix="%")
                )
                
                st.plotly_chart(fig, use_container_width=True)
        
        # Key insights
        if 'key_insights' in sentiment_analysis and sentiment_analysis['key_insights']:
            st.markdown("#### 🔍 Key Insights")
            
            for insight in sentiment_analysis['key_insights']:
                insight_type = insight.get('type', '').title()
                description = insight.get('description', '')
                
                if insight_type == 'Issue':
                    st.warning(f"**Issue:** {description}")
                elif insight_type == 'Strength':
                    st.success(f"**Strength:** {description}")
                else:
                    st.info(f"**{insight_type}:** {description}")
        
        # Recommendations
        if 'recommendations' in sentiment_analysis and sentiment_analysis['recommendations']:
            st.markdown("#### 📋 Recommendations")
            
            for rec in sentiment_analysis['recommendations']:
                priority = rec.get('priority', 'Medium')
                action = rec.get('action', '')
                reason = rec.get('reason', '')
                
                if priority == 'High' or priority == 'Critical':
                    st.error(f"**{priority} Priority:** {action}\n\n*Reason:* {reason}")
                elif priority == 'Medium':
                    st.warning(f"**Medium Priority:** {action}\n\n*Reason:* {reason}")
                else:
                    st.info(f"**Low Priority:** {action}\n\n*Reason:* {reason}")
    
    def _display_map(self, business_data: pd.DataFrame, trends_data: pd.DataFrame = None):
        """Display interactive map"""
        if business_data.empty:
            st.info("No business data to display on map.")
            return
        
        try:
            import folium
            from streamlit_folium import folium_static
            
            # Create map centered on average coordinates
            center_lat = business_data['latitude'].mean()
            center_lon = business_data['longitude'].mean()
            
            m = folium.Map(
                location=[center_lat, center_lon],
                zoom_start=13,
                tiles="CartoDB positron"
            )
            
            # Add business markers
            for _, business in business_data.iterrows():
                # Color by rating
                if business['rating'] >= 4.5:
                    color = 'green'
                elif business['rating'] >= 4.0:
                    color = 'orange'
                else:
                    color = 'red'
                
                popup_text = f"""
                <b>{business['name']}</b><br>
                Rating: {business['rating']} ⭐<br>
                Reviews: {business['review_count']}<br>
                Price: {business['price']}<br>
                <a href="{business['url']}" target="_blank">View on Yelp</a>
                """
                
                folium.CircleMarker(
                    location=[business['latitude'], business['longitude']],
                    radius=8,
                    popup=popup_text,
                    color=color,
                    fill=True,
                    fill_color=color,
                    fill_opacity=0.7
                ).add_to(m)
            
            folium_static(m, width=800, height=600)
            
        except ImportError:
            st.warning("Map visualization requires folium and streamlit-folium packages.")
            st.code("pip install folium streamlit-folium")
    
    def _display_recommendations(self, results: dict):
        """Display business recommendations"""
        st.markdown('<h2 class="sub-header">💡 Business Recommendations</h2>', unsafe_allow_html=True)
        
        recommendations = []
        
        # Recommendations from trend analysis
        if 'trends' in results and not results['trends'].empty:
            top_trend = results['trends'].iloc[0]
            recommendations.append({
                'priority': 'High',
                'title': f'Consider offering "{top_trend["product"].title()}"',
                'description': f'This is the highest trending product/service in your area with a score of {top_trend["trend_score"]:.1f}/100.',
                'category': 'Opportunity'
            })
        
        # Recommendations from price analysis
        if 'prices' in results:
            for product, analysis in results['prices'].items():
                if 'price_recommendations' in analysis:
                    for rec in analysis['price_recommendations']:
                        recommendations.append({
                            'priority': rec.get('priority', 'Medium'),
                            'title': rec.get('title', ''),
                            'description': rec.get('description', ''),
                            'category': 'Pricing'
                        })
        
        # Recommendations from sentiment analysis
        if 'sentiment' in results:
            sentiment_recs = results['sentiment'].get('recommendations', [])
            for rec in sentiment_recs:
                recommendations.append({
                    'priority': rec.get('priority', 'Medium'),
                    'title': rec.get('action', ''),
                    'description': rec.get('reason', ''),
                    'category': 'Customer Experience'
                })
        
        # Display recommendations
        if recommendations:
            # Sort by priority
            priority_order = {'Critical': 0, 'High': 1, 'Medium': 2, 'Low': 3}
            recommendations.sort(key=lambda x: priority_order.get(x['priority'], 4))
            
            for rec in recommendations:
                with st.container():
                    col1, col2 = st.columns([1, 4])
                    
                    with col1:
                        priority = rec['priority']
                        if priority == 'High' or priority == 'Critical':
                            st.error(f"**{priority} Priority**")
                        elif priority == 'Medium':
                            st.warning("**Medium Priority**")
                        else:
                            st.info("**Low Priority**")
                    
                    with col2:
                        st.markdown(f"**{rec['title']}**")
                        st.markdown(rec['description'])
                        st.caption(f"Category: {rec['category']}")
                    
                    st.divider()
        else:
            st.info("Enable different analysis types to get recommendations.")
    
    def _display_export_options(self, location: str, results: dict):
        """Display export/download options"""
        st.markdown("### 📥 Export Results")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("📊 Export as CSV", use_container_width=True):
                self._export_as_csv(location, results)
        
        with col2:
            if st.button("📋 Export as JSON", use_container_width=True):
                self._export_as_json(location, results)
        
        with col3:
            if st.button("📄 Generate PDF Report", use_container_width=True):
                st.info("PDF export requires additional setup. Coming soon!")
    
    def _export_as_csv(self, location: str, results: dict):
        """Export results as CSV"""
        import pandas as pd
        from io import StringIO
        
        output = StringIO()
        
        # Combine all data
        export_data = {}
        
        if 'trends' in results:
            export_data['trends'] = results['trends']
        
        # Create downloadable CSV
        if export_data:
            # For simplicity, export trends only
            if 'trends' in export_data:
                csv = export_data['trends'].to_csv(index=False)
                st.download_button(
                    label="Download Trends CSV",
                    data=csv,
                    file_name=f"trends_{location.replace(',', '_').replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv"
                )
    
    def _export_as_json(self, location: str, results: dict):
        """Export results as JSON"""
        import json
        
        # Prepare data for JSON export
        export_data = {
            'location': location,
            'generated_at': datetime.now().isoformat(),
            'results': results
        }
        
        json_str = json.dumps(export_data, indent=2, default=str)
        
        st.download_button(
            label="Download Full JSON Report",
            data=json_str,
            file_name=f"trend_report_{location.replace(',', '_').replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.json",
            mime="application/json"
        )
    
    def _save_results(self, location: str, results: dict):
        """Save results to file"""
        import json
        
        filename = f"results_{location.replace(',', '_').replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        filepath = RESULTS_DIR / filename
        
        # Convert DataFrames to dict
        serializable_results = {}
        for key, value in results.items():
            if isinstance(value, pd.DataFrame):
                serializable_results[key] = value.to_dict('records')
            else:
                serializable_results[key] = value
        
        data = {
            'location': location,
            'timestamp': datetime.now().isoformat(),
            'results': serializable_results
        }
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        
        st.sidebar.success(f"Results saved to: {filename}")
    
    def _load_sample_report(self):
        """Load and display sample report"""
        sample_data = {
            'location': 'New York, NY',
            'businesses_analyzed': 45,
            'trends': [
                {'product': 'coffee', 'trend_score': 85, 'category': 'High'},
                {'product': 'yoga', 'trend_score': 72, 'category': 'High'},
                {'product': 'cleaning', 'trend_score': 65, 'category': 'Medium'},
                {'product': 'tutoring', 'trend_score': 58, 'category': 'Medium'},
                {'product': 'car_wash', 'trend_score': 42, 'category': 'Low'}
            ]
        }
        
        st.session_state['run_analysis'] = True
        st.session_state['location'] = sample_data['location']
        st.rerun()
    
    def _show_landing_page(self):
        """Show the landing page"""
        st.markdown("""
        ## 🎯 How It Works
        
        1. **Enter your location** - Where is your business located?
        2. **Select business category** - What type of business do you have?
        3. **Configure analysis options** - Choose what to analyze
        4. **Get insights** - Discover trends, compare prices, understand sentiment
        
        ---
        
        ## 📊 What We Analyze
        
        ### 🔥 **Trend Detection**
        - What products/services are trending in your area
        - Based on social media, search trends, and business data
        - Real-time trend scoring
        
        ### 💰 **Price Comparison**
        - Competitor pricing analysis
        - Market segmentation (budget, mid-range, premium)
        - Pricing recommendations
        
        ### 😊 **Sentiment Analysis**
        - Customer reviews and social media sentiment
        - Aspect-based analysis (service, quality, price, etc.)
        - Trend analysis over time
        
        ### 📍 **Location Insights**
        - Interactive map of businesses
        - Competitive landscape visualization
        - Market saturation analysis
        
        ---
        
        ## 🚀 Quick Start
        
        Ready to get started? 
        
        1. **Get API Keys** (free):
           - [Yelp Fusion API](https://www.yelp.com/developers/v3/manage_app)
           - [Twitter API](https://developer.twitter.com/)
           - [Google Custom Search](https://developers.google.com/custom-search)
        
        2. **Add keys to `api_keys.env`**
        
        3. **Click 'Start Analysis' in the sidebar**
        
        ---
        
        ## 💡 Example Insights You'll Get
        
        > "**Coffee shops** are trending in Brooklyn with 85/100 trend score"
        
        > "**Average price for haircuts** is $45, but competitors range from $25-$75"
        
        > "**Customer sentiment for plumbers** is negative (-0.4) due to pricing issues"
        
        > "**3 high-growth areas** identified for yoga studios"
        
        ---
        
        ### 🛠️ Built For Small Businesses
        
        This tool helps small business owners:
        - **Discover opportunities** - Find untapped markets
        - **Understand competition** - Analyze competitor pricing and positioning
        - **Improve customer experience** - Learn from customer feedback
        - **Make data-driven decisions** - Based on real market data
        
        [**Click 'Start Analysis' in the sidebar to begin!**](#)
        """)

def main():
    """Main entry point"""
    dashboard = TrendingProductsDashboard()
    dashboard.run()

if __name__ == "__main__":
    main()
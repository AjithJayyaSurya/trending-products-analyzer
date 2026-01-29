# main.py
#!/usr/bin/env python3
"""
Main entry point for Trending Products Analyzer
"""

import sys
import argparse
from pathlib import Path

# Add current directory to path
sys.path.append(str(Path(__file__).parent))

def run_cli():
    """Run the application in CLI mode"""
    parser = argparse.ArgumentParser(description="Trending Products Analyzer")
    parser.add_argument("--location", type=str, default="New York, NY", help="Location to analyze")
    parser.add_argument("--category", type=str, default="restaurants", help="Business category")
    parser.add_argument("--output", type=str, help="Output file for results")
    parser.add_argument("--dashboard", action="store_true", help="Launch web dashboard")
    
    args = parser.parse_args()
    
    if args.dashboard:
        # Launch Streamlit dashboard
        import subprocess
        import os
        
        dashboard_path = Path(__file__).parent / "dashboard.py"
        subprocess.run(["streamlit", "run", str(dashboard_path)])
    else:
        # Run CLI analysis
        from data_collector import DataCollector
        from trend_detector import TrendDetector
        from price_comparator import PriceComparator
        from sentiment_analyzer import SentimentAnalyzer
        import json
        from datetime import datetime
        import pandas as pd
        
        print(f"🔍 Analyzing trends in {args.location}...")
        
        # Initialize components
        collector = DataCollector()
        trend_detector = TrendDetector()
        price_comparator = PriceComparator()
        sentiment_analyzer = SentimentAnalyzer()
        
        # Collect data
        print("1. Collecting business data...")
        business_data = collector.get_yelp_businesses(args.location, categories=args.category)
        
        if business_data.empty:
            print("❌ No businesses found!")
            return
        
        print("2. Collecting social trends...")
        social_data = collector.get_twitter_trends(args.location)
        
        print("3. Analyzing reviews...")
        reviews_data = []
        for business_id in business_data['id'].head(3):
            reviews = collector.get_yelp_reviews(business_id)
            reviews['business_id'] = business_id
            reviews_data.append(reviews)
        
        reviews_df = pd.concat(reviews_data, ignore_index=True) if reviews_data else pd.DataFrame()
        
        # Detect trends
        print("4. Detecting trending products...")
        trends = trend_detector.detect_trending_products(business_data, social_data, reviews_df)
        
        # Generate report
        report = {
            'location': args.location,
            'category': args.category,
            'timestamp': datetime.now().isoformat(),
            'business_count': len(business_data),
            'trending_products': trends.to_dict('records') if not trends.empty else [],
            'summary': {
                'avg_rating': float(business_data['rating'].mean()),
                'avg_reviews': float(business_data['review_count'].mean()),
                'top_categories': business_data['categories'].value_counts().head(5).to_dict()
            }
        }
        
        # Print results
        print("\n" + "="*60)
        print("📊 ANALYSIS RESULTS")
        print("="*60)
        print(f"Location: {args.location}")
        print(f"Businesses Analyzed: {len(business_data)}")
        print(f"Average Rating: {business_data['rating'].mean():.1f} ⭐")
        
        if not trends.empty:
            print("\n🔥 TOP TRENDING PRODUCTS/SERVICES:")
            for i, (_, row) in enumerate(trends.head(5).iterrows(), 1):
                print(f"{i}. {row['product'].title()} - Score: {row['trend_score']:.1f}/100")
        
        # Save to file if specified
        if args.output:
            with open(args.output, 'w') as f:
                json.dump(report, f, indent=2)
            print(f"\n💾 Results saved to: {args.output}")

def main():
    """Main function"""
    print("="*60)
    print("🚀 TRENDING PRODUCTS ANALYZER")
    print("="*60)
    print("\nOptions:")
    print("1. Launch web dashboard: python main.py --dashboard")
    print("2. Run CLI analysis: python main.py --location 'New York, NY' --category 'restaurants'")
    print("\nExample:")
    print("  python main.py --dashboard")
    print("  python main.py --location 'Brooklyn, NY' --output results.json")
    print("\n" + "="*60)
    
    # Check if any arguments provided
    if len(sys.argv) > 1:
        run_cli()
    else:
        # No arguments, ask user
        choice = input("\nChoose mode (1=Dashboard, 2=CLI): ").strip()
        
        if choice == "1":
            sys.argv.append("--dashboard")
            run_cli()
        elif choice == "2":
            location = input("Enter location (default: New York, NY): ").strip() or "New York, NY"
            category = input("Enter business category (default: restaurants): ").strip() or "restaurants"
            
            sys.argv.extend(["--location", location, "--category", category])
            run_cli()
        else:
            print("Invalid choice. Exiting.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Exiting...")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
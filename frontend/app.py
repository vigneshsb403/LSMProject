#!/usr/bin/env python3
"""
Streamlit frontend for real estate price prediction
"""

import streamlit as st
import folium
from streamlit_folium import st_folium
import requests
import pandas as pd
from pathlib import Path
import json

# Page configuration
st.set_page_config(
    page_title="Real Estate Price Predictor - South India",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API configuration
API_BASE_URL = "http://localhost:8001"

# South India bounds
SOUTH_INDIA_BOUNDS = {
    "north": 15.0,
    "south": 8.0,
    "east": 80.0,
    "west": 74.0
}

def create_map(center_lat=12.9716, center_lon=77.5946, zoom_start=10):
    """Create a folium map centered on South India"""
    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=zoom_start,
        min_zoom=5,
        max_zoom=18
    )

    # Add South India boundary (approximate)
    boundary_coords = [
        [SOUTH_INDIA_BOUNDS["north"], SOUTH_INDIA_BOUNDS["west"]],
        [SOUTH_INDIA_BOUNDS["north"], SOUTH_INDIA_BOUNDS["east"]],
        [SOUTH_INDIA_BOUNDS["south"], SOUTH_INDIA_BOUNDS["east"]],
        [SOUTH_INDIA_BOUNDS["south"], SOUTH_INDIA_BOUNDS["west"]],
        [SOUTH_INDIA_BOUNDS["north"], SOUTH_INDIA_BOUNDS["west"]]
    ]

    folium.Polygon(
        locations=boundary_coords,
        color='blue',
        weight=2,
        fill=True,
        fill_color='blue',
        fill_opacity=0.1,
        popup="South India Region"
    ).add_to(m)

    return m

def main():
    st.title("🏠 Real Estate Price Predictor - South India")
    st.markdown("Predict property price growth based on building characteristics and location data")

    # Sidebar for inputs
    st.sidebar.header("Property Details")

    # Interactive map for location selection
    st.sidebar.subheader("📍 Select Location on Map")

    # Create initial map
    initial_lat, initial_lon = 12.9716, 77.5946
    m = create_map(initial_lat, initial_lon)

    # Use st_folium for interactive map
    map_data = st_folium(m, height=400, width=400)

    # Extract coordinates from map click
    lat, lon = initial_lat, initial_lon
    if map_data and map_data.get("last_clicked"):
        lat = map_data["last_clicked"]["lat"]
        lon = map_data["last_clicked"]["lng"]
        st.sidebar.success(f"📍 Selected: {lat:.4f}, {lon:.4f}")

    # Display current coordinates
    st.sidebar.write(f"**Latitude:** {lat:.4f}")
    st.sidebar.write(f"**Longitude:** {lon:.4f}")

    # Fetch location data automatically
    location_data = None
    try:
        response = requests.get(
            f"{API_BASE_URL}/location-data",
            params={"lat": lat, "lon": lon},
            timeout=5
        )
        if response.status_code == 200:
            location_data = response.json()
            st.sidebar.success(f"📊 Data loaded for: {location_data.get('nearest_city', 'Unknown')}")
        else:
            st.sidebar.warning("⚠️ Could not fetch location data")
    except:
        st.sidebar.warning("⚠️ Could not connect to data service")

    # Display fetched data
    if location_data:
        st.sidebar.subheader("📊 Location Data")
        st.sidebar.write(f"**Population Density:** {location_data['population_density']:,} persons/sq km")
        st.sidebar.write(f"**Air Quality (AQI):** {location_data['aqi']} ({location_data['pollution_level'].replace('_', ' ').title()})")

        population_density = location_data['population_density']
        pollution_level = location_data['pollution_level']
    else:
        # Fallback values
        population_density = 5000
        pollution_level = "good"

    # Building characteristics
    st.sidebar.subheader("🏢 Building Details")

    building_height = st.sidebar.slider(
        "Building Height (meters)",
        min_value=1,
        max_value=100,
        value=25,
        step=1
    )

    building_age = st.sidebar.slider(
        "Building Age (years)",
        min_value=0,
        max_value=50,
        value=5,
        step=1
    )

    area = st.sidebar.slider(
        "Property Area (sq ft)",
        min_value=100,
        max_value=10000,
        value=1200,
        step=50
    )

    # Economic factors
    st.sidebar.subheader("💰 Market Details")

    current_price = st.sidebar.number_input(
        "Current Market Price (₹ per sq ft)",
        min_value=500,
        max_value=50000,
        value=5000,
        step=100
    )


    # Prediction button
    if st.sidebar.button("🔮 Predict Price Growth", type="primary"):
        with st.spinner("Analyzing property data..."):
            try:
                # Prepare request data
                request_data = {
                    "building_height": building_height,
                    "population_density": population_density,
                    "pollution_level": pollution_level,
                    "current_price": current_price,
                    "location_lat": lat,
                    "location_lon": lon,
                    "building_age": building_age,
                    "area": area
                }

                # Make API call
                response = requests.post(
                    f"{API_BASE_URL}/predict",
                    json=request_data,
                    timeout=10
                )

                if response.status_code == 200:
                    result = response.json()

                    # Display results
                    st.success("Prediction completed!")

                    col1, col2 = st.columns(2)

                    with col1:
                        if result["price_growth"]:
                            st.metric(
                                "Price Prediction",
                                "📈 Will Grow",
                                f"+{result['probabilities']['growth']:.1%}"
                            )
                        else:
                            st.metric(
                                "Price Prediction",
                                "📉 Won't Grow",
                                f"{result['probabilities']['no_growth']:.1%}"
                            )

                    with col2:
                        st.metric(
                            "Confidence",
                            f"{result['confidence']:.1%}",
                            "Model Certainty"
                        )

                    # Detailed results
                    st.subheader("📊 Detailed Analysis")
                    st.info(result["message"])

                    # Show probabilities
                    st.subheader("🎯 Prediction Probabilities")
                    prob_df = pd.DataFrame({
                        "Outcome": ["Price Growth", "No Growth"],
                        "Probability": [
                            f"{result['probabilities']['growth']:.1%}",
                            f"{result['probabilities']['no_growth']:.1%}"
                        ]
                    })
                    st.table(prob_df)

                    # Feature importance visualization
                    st.subheader("🔍 Key Factors Considered")
                    factors = {
                        "Building Height": f"{building_height}m",
                        "Population Density": f"{population_density:,} persons/sq km",
                        "Air Quality": f"{pollution_level.replace('_', ' ').title()} (AQI: {location_data.get('aqi', 'N/A') if location_data else 'N/A'})",
                        "Current Price": f"₹{current_price:,}/sq ft",
                        "Location": f"{lat:.4f}°N, {lon:.4f}°E ({location_data.get('nearest_city', 'Unknown') if location_data else 'Unknown'})",
                        "Building Age": f"{building_age} years",
                        "Property Area": f"{area:,} sq ft"
                    }

                    factors_df = pd.DataFrame(
                        list(factors.items()),
                        columns=["Factor", "Value"]
                    )
                    st.table(factors_df)

                else:
                    st.error(f"API Error: {response.status_code} - {response.text}")

            except requests.exceptions.RequestException as e:
                st.error(f"Connection Error: Could not connect to prediction service. {str(e)}")
                st.info("Make sure the backend API is running on http://localhost:8001")

    # Information section
    st.markdown("---")
    st.subheader("ℹ️ About This Tool")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
        **How it works:**
        - 🗺️ **Click on the interactive map** to select your property location
        - 📊 **Data is automatically fetched** for your selected location (population density, air quality)
        - 🏢 **Enter building characteristics** (height, age, area, price)
        - 🤖 **Our ML model analyzes** historical data and current trends
        - 📈 **Get instant predictions** on whether property prices will grow

        **Data Sources:**
        - 🏗️ Open Buildings 2.5D Temporal Dataset (Google)
        - 👥 Population density statistics by city
        - 🌫️ Air quality monitoring data by location
        """)

    with col2:
        st.markdown("""
        **Smart Location Intelligence:**
        - 📍 **Click-to-select**: Just click anywhere on South India map
        - 🔍 **Auto-lookup**: Finds nearest city data automatically
        - 📊 **Real-time data**: Population density and AQI loaded instantly
        - 🎯 **Precise coordinates**: Latitude/longitude from your map click

        **Factors Analyzed:**
        - 🏗️ Building height and age
        - 👥 Population density trends
        - 🌫️ Air pollution levels (AQI)
        - 💰 Current market prices
        - 📍 Geographic location
        - 📐 Property characteristics

        **Geographic Coverage:**
        - Karnataka, Tamil Nadu, Kerala
        - Andhra Pradesh, Telangana
        - Goa, Puducherry
        """)

    # Footer
    st.markdown("---")
    st.markdown("*Built with Streamlit, FastAPI, and Machine Learning for South Indian real estate market analysis*")

if __name__ == "__main__":
    main()

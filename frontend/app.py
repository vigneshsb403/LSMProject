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
from folium.plugins import Draw

# Page configuration
st.set_page_config(
    page_title="Land Price Predictor - South India",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API configuration
API_BASE_URL = "http://localhost:8001"

# South India bounds (expanded to include wider region including Odisha and West Bengal)
SOUTH_INDIA_BOUNDS = {
    "north": 20.0,
    "south": 7.0,
    "east": 95.0,
    "west": 72.0
}

def create_map(center_lat=12.9716, center_lon=77.5946, zoom_start=10, marker=None):
    """Create a folium map centered on South India with optional single marker"""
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

    if marker and all(k in marker for k in ("lat", "lon")):
        folium.Marker([marker["lat"], marker["lon"]]).add_to(m)

    Draw(
        draw_options={
            "polyline": False,
            "polygon": False,
            "circle": False,
            "circlemarker": False,
            "rectangle": False,
            "marker": True
        },
        edit_options={"edit": False, "remove": True}
    ).add_to(m)

    return m

def main():
    st.markdown("""
    <style>
        .main .block-container {
            font-size: 18px;
        }
        h1 {
            font-size: 2.5rem !important;
        }
        h2 {
            font-size: 2rem !important;
        }
        h3 {
            font-size: 1.5rem !important;
        }
        [data-testid="stSidebar"] {
            font-size: 16px;
        }
        [data-testid="stSidebar"] h1 {
            font-size: 1.8rem !important;
        }
        [data-testid="stSidebar"] h2 {
            font-size: 1.5rem !important;
        }
        [data-testid="stSidebar"] h3 {
            font-size: 1.3rem !important;
        }
        .stMarkdown {
            font-size: 18px;
        }
        p, div, span {
            font-size: 18px !important;
        }
    </style>
    """, unsafe_allow_html=True)
    
    st.title("🏠 Land Price Predictor - South India")
    st.markdown("Predict land price growth using building height as a proxy and location data")

    # Sidebar for inputs
    st.sidebar.header("Property Details")

    # Interactive map for location selection
    st.sidebar.subheader("📍 Select Location on Map")

    # Create initial map and persist coords
    initial_lat, initial_lon = 12.9716, 77.5946
    if 'coords' not in st.session_state:
        st.session_state['coords'] = {"lat": initial_lat, "lon": initial_lon}

    coords_changed = False

    # Render map with single marker at current coords
    m = create_map(
        st.session_state['coords']["lat"],
        st.session_state['coords']["lon"],
        marker=st.session_state['coords']
    )

    map_data = st_folium(
        m,
        height=400,
        width=400,
        key="map",
        returned_objects=["last_active_drawing", "all_drawings", "last_clicked"]
    )

    # Update coords from drawn marker (preferred) or click (fallback)
    new_lat = None
    new_lon = None
    if map_data and map_data.get("last_active_drawing"):
        feat = map_data["last_active_drawing"]
        geom = feat.get("geometry", {}) if isinstance(feat, dict) else {}
        if geom.get("type") == "Point":
            coords = geom.get("coordinates", [])
            if isinstance(coords, list) and len(coords) >= 2:
                new_lon, new_lat = coords[0], coords[1]
    if new_lat is None and map_data and map_data.get("last_clicked"):
        new_lat = map_data["last_clicked"]["lat"]
        new_lon = map_data["last_clicked"]["lng"]
    if new_lat is not None and new_lon is not None:
        in_bounds = (
            SOUTH_INDIA_BOUNDS["south"] <= new_lat <= SOUTH_INDIA_BOUNDS["north"]
            and SOUTH_INDIA_BOUNDS["west"] <= new_lon <= SOUTH_INDIA_BOUNDS["east"]
        )
        if in_bounds:
            prev = st.session_state['coords']
            if abs(prev["lat"] - new_lat) > 1e-9 or abs(prev["lon"] - new_lon) > 1e-9:
                st.session_state['coords'] = {"lat": new_lat, "lon": new_lon}
                coords_changed = True
            st.sidebar.success(f"📍 Selected: {new_lat:.4f}, {new_lon:.4f}")
        else:
            st.sidebar.warning("Select a point within South India bounds (lat 7–20, lon 72–95)")

    lat = st.session_state['coords']["lat"]
    lon = st.session_state['coords']["lon"]
    st.sidebar.write(f"**Latitude:** {lat:.4f}")
    st.sidebar.write(f"**Longitude:** {lon:.4f}")

    # Fetch location data for current coords
    location_data = None
    building_heights = None
    in_bounds_current = (
        SOUTH_INDIA_BOUNDS["south"] <= lat <= SOUTH_INDIA_BOUNDS["north"]
        and SOUTH_INDIA_BOUNDS["west"] <= lon <= SOUTH_INDIA_BOUNDS["east"]
    )
    if in_bounds_current:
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
                st.sidebar.warning("Could not fetch location data")
        except requests.exceptions.RequestException:
            st.sidebar.warning("Could not connect to data service")
        # Fetch building heights trend (non-blocking importance)
        try:
            bh_resp = requests.get(
                f"{API_BASE_URL}/building-heights",
                params={"lat": lat, "lon": lon, "radius_m": 200},
                timeout=8,
            )
            if bh_resp.status_code == 200:
                building_heights = bh_resp.json()
            else:
                building_heights = {"trend": "unknown"}
        except requests.exceptions.RequestException:
            building_heights = {"trend": "unknown"}
    else:
        st.sidebar.info("Pick a location within South India bounds to load data")

    # Display fetched data
    population_density = None
    pollution_level = None
    if location_data:
        st.sidebar.subheader("📊 Location Data")
        st.sidebar.write(f"**Population Density:** {location_data['population_density']:,} persons/sq km")
        st.sidebar.write(f"**Air Quality (AQI):** {location_data['aqi']} ({location_data['pollution_level'].replace('_', ' ').title()})")
        population_density = location_data['population_density']
        pollution_level = location_data['pollution_level']

    # Building heights signal
    if building_heights:
        st.sidebar.subheader("🏗️ Open Buildings Signal")
        latest_mean = building_heights.get("latest_mean_m")
        diff_m = building_heights.get("diff_m")
        trend = building_heights.get("trend", "unknown")
        if latest_mean is not None:
            st.sidebar.write(f"**Avg Height (latest):** {latest_mean:.1f} m")
        if diff_m is not None:
            st.sidebar.write(f"**Δ Height (latest vs prev):** {diff_m:+.1f} m")
        st.sidebar.write(f"**Trend:** {str(trend).title()}")

    st.subheader("Open Buildings Insight")
    if building_heights and isinstance(building_heights, dict):
        latest_mean = building_heights.get("latest_mean_m")
        prev_mean = building_heights.get("previous_mean_m")
        diff_m = building_heights.get("diff_m")
        trend = building_heights.get("trend", "unknown")
        if latest_mean is not None and prev_mean is not None and diff_m is not None:
            st.write(f"Avg height latest: {latest_mean:.1f} m; previous: {prev_mean:.1f} m; change: {diff_m:+.1f} m.")
        st.write(f"Trend: {str(trend).title()}")
        if trend == "increasing":
            st.success("Heights rising nearby → land prices likely to increase.")
        elif trend == "decreasing":
            st.warning("Heights declining nearby → potential price softening.")
        elif trend == "stable":
            st.info("Heights stable nearby → neutral price signal.")
        else:
            st.info("Trend unavailable for this location.")
    else:
        st.info("Open Buildings trend unavailable for this location.")

    st.markdown("---")
    st.subheader("💰 Land Price Prediction")
    
    if location_data and building_heights and in_bounds_current:
        try:
            latest_mean = building_heights.get("latest_mean_m", 15.0)
            trend = building_heights.get("trend", "stable")
            
            prediction_request = {
                "building_height": latest_mean,
                "population_density": location_data['population_density'],
                "pollution_level": location_data['pollution_level'],
                "aqi": location_data['aqi'],
                "location_lat": lat,
                "location_lon": lon,
                "building_trend": trend,
                "building_age": 10.0,
                "area": 1000.0
            }
            
            pred_response = requests.post(
                f"{API_BASE_URL}/predict-land-price",
                json=prediction_request,
                timeout=10
            )
            
            if pred_response.status_code == 200:
                prediction_result = pred_response.json()
                predicted_price = prediction_result['predicted_price_per_sqft']
                recommendation = prediction_result['recommendation']
                reason = prediction_result['reason']
                should_buy = prediction_result['should_buy']
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.metric(
                        label="Predicted Land Price",
                        value=f"₹{predicted_price:,.0f}",
                        help="Price per square foot"
                    )
                
                with col2:
                    if should_buy:
                        st.success(f"✅ **{recommendation}**")
                    else:
                        st.error(f"❌ **{recommendation}**")
                
                st.write(f"**Reason:** {reason}")
                
                if should_buy:
                    st.info("💡 This location shows good value based on current market conditions, building trends, population density, and air quality.")
                else:
                    st.warning("⚠️ The predicted price suggests this may not be the best investment opportunity at this time.")
            else:
                st.warning("Could not fetch price prediction")
        except requests.exceptions.RequestException:
            st.warning("Could not connect to prediction service")
    else:
        st.info("Select a location within South India bounds and wait for data to load to see price prediction.")

    # Information section
    st.markdown("---")
    st.subheader("ℹ️ About This Tool")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
        **How it works:**
        - 🗺️ **Click on the interactive map** to select your property location
        - 📊 **Data is automatically fetched** for your selected location (population density, air quality)
        - 🏢 **Use building characteristics** (height, age, area) as proxies
        - 🤖 **Our ML model analyzes** historical data and current trends
        - 📈 **Get instant predictions** on whether land prices will grow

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
        - Andhra Pradesh, Telangana, Odisha
        - West Bengal, Goa, Puducherry
        """)

    # Footer
    st.markdown("---")
    st.markdown("*Built with Streamlit, FastAPI, and Machine Learning for South Indian real estate market analysis*")

if __name__ == "__main__":
    main()

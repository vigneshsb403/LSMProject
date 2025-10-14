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

    # Building characteristics
    st.sidebar.subheader("🏢 Site Context")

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
    st.sidebar.subheader("💰 Land Market Details")

    current_price = st.sidebar.number_input(
        "Current Land Price (₹ per sq ft)",
        min_value=500,
        max_value=50000,
        value=5000,
        step=100
    )


    def predict_and_render():
        with st.spinner("Analyzing land data..."):
            try:
                if population_density is None or pollution_level is None:
                    st.warning("Location data unavailable. Pick a valid location.")
                    return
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
                response = requests.post(
                    f"{API_BASE_URL}/predict",
                    json=request_data,
                    timeout=10
                )
                if response.status_code == 200:
                    result = response.json()
                    st.success("Prediction completed!")
                    col1, col2 = st.columns(2)
                    with col1:
                        if result["price_growth"]:
                            st.metric("Land Price Prediction", "📈 Will Grow", f"+{result['probabilities']['growth']:.1%}")
                        else:
                            st.metric("Land Price Prediction", "📉 Won't Grow", f"{result['probabilities']['no_growth']:.1%}")
                    with col2:
                        st.metric("Confidence", f"{result['confidence']:.1%}", "Model Certainty")
                    st.subheader("📊 Detailed Analysis")
                    st.info(result["message"])
                    st.subheader("🎯 Prediction Probabilities")
                    prob_df = pd.DataFrame({
                        "Outcome": ["Land Price Growth", "No Growth"],
                        "Probability": [
                            f"{result['probabilities']['growth']:.1%}",
                            f"{result['probabilities']['no_growth']:.1%}"
                        ]
                    })
                    st.table(prob_df)
                    st.subheader("🔍 Key Factors Considered")
                    factors = {
                        "Building Height": f"{building_height}m",
                        "Population Density": f"{population_density:,} persons/sq km",
                        "Air Quality": f"{(pollution_level or '').replace('_', ' ').title()} (AQI: {location_data.get('aqi', 'N/A') if location_data else 'N/A'})",
                        "Current Land Price": f"₹{current_price:,}/sq ft",
                        "Location": f"{lat:.4f}°N, {lon:.4f}°E ({location_data.get('nearest_city', 'Unknown') if location_data else 'Unknown'})",
                        "Building Age": f"{building_age} years",
                        "Property Area": f"{area:,} sq ft"
                    }
                    factors_df = pd.DataFrame(list(factors.items()), columns=["Factor", "Value"])
                    st.table(factors_df)
                else:
                    st.error(f"API Error: {response.status_code} - {response.text}")
            except requests.exceptions.RequestException as e:
                st.error(f"Connection Error: Could not connect to prediction service. {str(e)}")
                st.info("Make sure the backend API is running on http://localhost:8001")

    auto_predict = st.sidebar.checkbox("Auto-predict on pin", value=True)
    predict_ready = location_data is not None and in_bounds_current
    if auto_predict and coords_changed and predict_ready:
        predict_and_render()
    else:
        if st.sidebar.button("🔮 Predict Price Growth", type="primary", disabled=not predict_ready):
            predict_and_render()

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

#!/usr/bin/env python3
"""
FastAPI backend for land price prediction
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional
import uvicorn
import sys
import os
from pathlib import Path

# Add models directory to path
sys.path.append(str(Path(__file__).parent.parent))

from models.price_prediction_model import PricePredictionModel
from backend.gee_client import get_height_trend

app = FastAPI(
    title="Land Price Growth Prediction API",
    description="API for predicting land price growth in South India",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize model
model = PricePredictionModel()

class PredictionRequest(BaseModel):
    building_height: float = Field(..., description="Building height in meters", ge=1, le=100)
    population_density: int = Field(..., description="Population density in persons per sq km", ge=100, le=20000)
    pollution_level: str = Field(..., description="Pollution level", pattern="^(good|moderate|unhealthy_sensitive|unhealthy)$")
    current_price: float = Field(..., description="Current land price per sq ft", ge=500, le=50000)
    location_lat: float = Field(..., description="Latitude", ge=7, le=20)
    location_lon: float = Field(..., description="Longitude", ge=72, le=95)
    building_age: float = Field(..., description="Building age in years", ge=0, le=50)
    area: float = Field(..., description="Property area in sq ft", ge=100, le=10000)

class PredictionResponse(BaseModel):
    price_growth: bool
    confidence: float
    probabilities: dict
    message: str

class LandPriceRequest(BaseModel):
    building_height: Optional[float] = Field(None, description="Building height in meters")
    population_density: int = Field(..., description="Population density in persons per sq km")
    pollution_level: str = Field(..., description="Pollution level", pattern="^(good|moderate|unhealthy_sensitive|unhealthy)$")
    aqi: int = Field(..., description="Air Quality Index")
    location_lat: float = Field(..., description="Latitude", ge=7, le=20)
    location_lon: float = Field(..., description="Longitude", ge=72, le=95)
    building_trend: Optional[str] = Field(None, description="Building trend", pattern="^(increasing|decreasing|stable|unknown)$")
    building_age: Optional[float] = Field(None, description="Building age in years")
    area: Optional[float] = Field(None, description="Property area in sq ft")

class LandPriceResponse(BaseModel):
    predicted_price_per_sqft: float
    recommendation: str
    reason: str
    should_buy: bool

@app.get("/")
async def root():
    return {"message": "Land Price Growth Prediction API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.post("/predict", response_model=PredictionResponse)
async def predict_price_growth(request: PredictionRequest):
    """
    Predict if land price will grow based on building and location features
    """
    try:
        # Convert request to dict
        features = request.dict()

        # Make prediction
        result = model.predict_price_growth(features)

        # Create response message
        growth_text = "grow" if result['price_growth'] else "not grow"
        message = f"Based on the provided features, the land price is predicted to {growth_text} with {result['confidence']:.1%} confidence."

        response = PredictionResponse(
            price_growth=result['price_growth'],
            confidence=result['confidence'],
            probabilities=result['probabilities'],
            message=message
        )

        return response

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")

@app.get("/pollution-levels")
async def get_pollution_levels():
    """Get available pollution level options"""
    return {
        "levels": ["good", "moderate", "unhealthy_sensitive", "unhealthy"],
        "descriptions": {
            "good": "AQI 0-50: Good air quality",
            "moderate": "AQI 51-100: Moderate air quality",
            "unhealthy_sensitive": "AQI 101-150: Unhealthy for sensitive groups",
            "unhealthy": "AQI 151-200: Unhealthy"
        }
    }

@app.get("/south-india-bounds")
async def get_south_india_bounds():
    """Get geographic bounds for South India"""
    return {
        "bounds": {
            "north": 20.0,
            "south": 7.0,
            "east": 95.0,
            "west": 72.0
        },
        "states": [
            "Karnataka", "Tamil Nadu", "Kerala", "Andhra Pradesh",
            "Telangana", "Goa", "Puducherry", "Odisha", "West Bengal"
        ]
    }

@app.get("/location-data")
async def get_location_data(lat: float, lon: float):
    """
    Get population density and air quality data for a specific location
    """
    try:
        import pandas as pd
        import os
        from pathlib import Path

        # Load datasets
        data_dir = Path("data")

        # Load population data
        pop_file = data_dir / "population_density.csv"
        if pop_file.exists():
            pop_df = pd.read_csv(pop_file)

            # Find nearest city/location based on coordinates
            pop_df['distance'] = ((pop_df['latitude'] - lat)**2 + (pop_df['longitude'] - lon)**2)**0.5
            nearest_pop = pop_df.loc[pop_df['distance'].idxmin()]

            population_density = nearest_pop['population_density']
            nearest_city = nearest_pop['city']
        else:
            population_density = 5000  # Default value
            nearest_city = "Unknown"

        # Load pollution data
        pollution_file = data_dir / "pollution_data.csv"
        if pollution_file.exists():
            pollution_df = pd.read_csv(pollution_file)

            # Find nearest city/location based on coordinates
            pollution_df['distance'] = ((pollution_df['latitude'] - lat)**2 + (pollution_df['longitude'] - lon)**2)**0.5
            nearest_pollution = pollution_df.loc[pollution_df['distance'].idxmin()]

            aqi = nearest_pollution['aqi']
            pollution_level = nearest_pollution['pollution_level']
            nearest_pollution_city = nearest_pollution['city']
        else:
            aqi = 50  # Default value
            pollution_level = "good"
            nearest_pollution_city = "Unknown"

        return {
            "population_density": int(population_density),
            "aqi": int(aqi),
            "pollution_level": pollution_level,
            "nearest_city": nearest_city,
            "nearest_pollution_city": nearest_pollution_city
        }

    except Exception as e:
        # Return default values if data loading fails
        return {
            "population_density": 5000,
            "aqi": 50,
            "pollution_level": "good",
            "nearest_city": "Default Location",
            "nearest_pollution_city": "Default Location",
            "error": str(e)
        }

@app.get("/building-heights")
async def building_heights(lat: float, lon: float, radius_m: int = 1000):
    """Get average building height trend for the latest two timestamps within radius."""
    try:
        result = get_height_trend(lat=lat, lon=lon, radius_m=radius_m)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch building heights: {str(e)}")

@app.post("/predict-land-price", response_model=LandPriceResponse)
async def predict_land_price(request: LandPriceRequest):
    """
    Predict land price per sq ft and provide buy/don't buy recommendation
    Uses all available location and building data
    """
    try:
        features = request.dict()
        
        result = model.predict_land_price(features)
        
        response = LandPriceResponse(
            predicted_price_per_sqft=result['predicted_price_per_sqft'],
            recommendation=result['recommendation'],
            reason=result['reason'],
            should_buy=result['should_buy']
        )
        
        return response
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Land price prediction failed: {str(e)}")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)

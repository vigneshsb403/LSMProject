#!/usr/bin/env python3
"""
Script to collect population density and pollution data for South India
"""

import os
import requests
import pandas as pd
import geopandas as gpd
from pathlib import Path
import json
from datetime import datetime

class DataCollector:
    def __init__(self, data_dir="data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)

    def collect_population_density(self):
        """
        Collect population density data for South Indian cities/districts
        Using WorldPop or similar open datasets
        """
        print("Collecting population density data...")

        # South Indian states and major cities
        south_india_regions = {
            'karnataka': ['Bangalore', 'Mysore', 'Mangalore', 'Hubli'],
            'tamil_nadu': ['Chennai', 'Coimbatore', 'Madurai', 'Tiruchirappalli'],
            'kerala': ['Thiruvananthapuram', 'Kochi', 'Kozhikode', 'Thrissur'],
            'andhra_pradesh': ['Hyderabad', 'Visakhapatnam', 'Vijayawada', 'Tirupati'],
            'telangana': ['Hyderabad', 'Warangal', 'Nizamabad'],
            'goa': ['Panaji', 'Margao'],
            'pondicherry': ['Puducherry']
        }

        population_data = []

        # Using approximate population density data (in persons per sq km)
        # In a real implementation, you'd use APIs like WorldPop or Census data
        density_data = {
            'Bangalore': 12000,
            'Chennai': 10000,
            'Hyderabad': 9500,
            'Thiruvananthapuram': 5500,
            'Kochi': 6000,
            'Coimbatore': 4500,
            'Mysore': 3200,
            'Mangalore': 2800,
            'Madurai': 3800,
            'Tiruchirappalli': 3200,
            'Visakhapatnam': 4100,
            'Vijayawada': 3800,
            'Kozhikode': 4200,
            'Thrissur': 3500,
            'Warangal': 2800,
            'Panaji': 2500,
            'Puducherry': 2600
        }

        for state, cities in south_india_regions.items():
            for city in cities:
                if city in density_data:
                    population_data.append({
                        'state': state,
                        'city': city,
                        'population_density': density_data[city],
                        'latitude': self._get_city_coordinates(city)[0],
                        'longitude': self._get_city_coordinates(city)[1]
                    })

        df = pd.DataFrame(population_data)
        output_path = self.data_dir / "population_density.csv"
        df.to_csv(output_path, index=False)
        print(f"Saved population density data to {output_path}")
        return df

    def collect_pollution_data(self):
        """
        Collect air pollution data for South Indian cities
        Using open APIs like OpenWeatherMap or WAQI
        """
        print("Collecting pollution data...")

        cities = [
            'Bangalore', 'Chennai', 'Hyderabad', 'Thiruvananthapuram',
            'Kochi', 'Coimbatore', 'Mysore', 'Mangalore', 'Madurai',
            'Tiruchirappalli', 'Visakhapatnam', 'Vijayawada'
        ]

        pollution_data = []

        # Using approximate AQI (Air Quality Index) values
        # In production, use real APIs like WAQI or CPCB data
        aqi_data = {
            'Bangalore': 85,
            'Chennai': 92,
            'Hyderabad': 110,
            'Thiruvananthapuram': 45,
            'Kochi': 55,
            'Coimbatore': 65,
            'Mysore': 50,
            'Mangalore': 40,
            'Madurai': 70,
            'Tiruchirappalli': 60,
            'Visakhapatnam': 75,
            'Vijayawada': 80
        }

        for city in cities:
            if city in aqi_data:
                lat, lon = self._get_city_coordinates(city)
                pollution_data.append({
                    'city': city,
                    'aqi': aqi_data[city],
                    'latitude': lat,
                    'longitude': lon,
                    'pollution_level': self._classify_pollution(aqi_data[city])
                })

        df = pd.DataFrame(pollution_data)
        output_path = self.data_dir / "pollution_data.csv"
        df.to_csv(output_path, index=False)
        print(f"Saved pollution data to {output_path}")
        return df

    def _get_city_coordinates(self, city):
        """Get approximate coordinates for South Indian cities"""
        coordinates = {
            'Bangalore': (12.9716, 77.5946),
            'Chennai': (13.0827, 80.2707),
            'Hyderabad': (17.3850, 78.4867),
            'Thiruvananthapuram': (8.5241, 76.9366),
            'Kochi': (9.9312, 76.2673),
            'Coimbatore': (11.0168, 76.9558),
            'Mysore': (12.2958, 76.6394),
            'Mangalore': (12.9141, 74.8560),
            'Madurai': (9.9252, 78.1198),
            'Tiruchirappalli': (10.7905, 78.7047),
            'Visakhapatnam': (17.6868, 83.2185),
            'Vijayawada': (16.5062, 80.6480),
            'Kozhikode': (11.2588, 75.7804),
            'Thrissur': (10.5276, 76.2144),
            'Warangal': (17.9689, 79.5941),
            'Panaji': (15.4909, 73.8278),
            'Puducherry': (11.9416, 79.8083)
        }
        return coordinates.get(city, (0, 0))

    def _classify_pollution(self, aqi):
        """Classify pollution level based on AQI"""
        if aqi <= 50:
            return 'good'
        elif aqi <= 100:
            return 'moderate'
        elif aqi <= 150:
            return 'unhealthy_sensitive'
        elif aqi <= 200:
            return 'unhealthy'
        elif aqi <= 300:
            return 'very_unhealthy'
        else:
            return 'hazardous'

def main():
    collector = DataCollector()

    print("Starting data collection for South India...")

    # Collect population density data
    pop_df = collector.collect_population_density()
    print(f"Collected population data for {len(pop_df)} cities")

    # Collect pollution data
    pollution_df = collector.collect_pollution_data()
    print(f"Collected pollution data for {len(pollution_df)} cities")

    print("Data collection completed!")

if __name__ == "__main__":
    main()

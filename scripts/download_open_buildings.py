#!/usr/bin/env python3
"""
Script to download and process Open Buildings 2.5D Temporal Dataset for South India
"""

import os
import requests
import geopandas as gpd
import pandas as pd
from shapely.geometry import Polygon
import json
from pathlib import Path

# South India bounding box (approximate)
SOUTH_INDIA_BOUNDS = {
    'north': 15.0,  # Northernmost point
    'south': 8.0,   # Southernmost point
    'east': 80.0,   # Easternmost point
    'west': 74.0    # Westernmost point
}

class OpenBuildingsDownloader:
    def __init__(self, data_dir="data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)

    def download_buildings_data(self, region_bounds=None):
        """
        Download Open Buildings data for specified region
        The Open Buildings dataset is available through Google Cloud Storage
        """
        if region_bounds is None:
            region_bounds = SOUTH_INDIA_BOUNDS

        print(f"Downloading Open Buildings data for region: {region_bounds}")

        # Open Buildings v3 is available through Google Cloud
        # We'll use the Google Cloud Storage URLs
        base_url = "https://storage.googleapis.com/open-buildings-data/v3/polygons_s2_level_4_gzip"

        # For South India, we need to download multiple tiles
        # The dataset is organized by S2 cells at level 4
        tiles = self._get_south_india_tiles()

        all_buildings = []

        for tile_id in tiles[:5]:  # Start with first 5 tiles for testing
            try:
                tile_url = f"{base_url}/{tile_id}_buildings.csv.gz"
                print(f"Downloading tile: {tile_id}")

                # Download and process tile
                df = pd.read_csv(tile_url, compression='gzip')

                # Filter for South India bounds
                df = self._filter_to_region(df, region_bounds)

                if not df.empty:
                    all_buildings.append(df)
                    print(f"Processed {len(df)} buildings from tile {tile_id}")

            except Exception as e:
                print(f"Error downloading tile {tile_id}: {e}")
                continue

        if all_buildings:
            combined_df = pd.concat(all_buildings, ignore_index=True)
            output_path = self.data_dir / "south_india_buildings.parquet"
            combined_df.to_parquet(output_path)
            print(f"Saved {len(combined_df)} buildings to {output_path}")
            return combined_df

        return pd.DataFrame()

    def _get_south_india_tiles(self):
        """
        Get S2 level 4 tile IDs that cover South India
        This is a simplified version - in practice you'd calculate these properly
        """
        # These are example tile IDs - you would need to calculate actual S2 tiles
        # covering South India
        south_india_tiles = [
            "4b8c", "4b8d", "4b8e", "4b9c", "4b9d", "4b9e",
            "4bac", "4bad", "4bae", "4bbc", "4bbd", "4bbe"
        ]
        return south_india_tiles

    def _filter_to_region(self, df, bounds):
        """Filter buildings to specified geographic bounds"""
        if 'longitude' in df.columns and 'latitude' in df.columns:
            mask = (
                (df['latitude'] >= bounds['south']) &
                (df['latitude'] <= bounds['north']) &
                (df['longitude'] >= bounds['west']) &
                (df['longitude'] <= bounds['east'])
            )
            return df[mask]
        return df

    def download_temporal_data(self):
        """
        Download temporal building height data
        """
        print("Downloading temporal building data...")

        # The temporal dataset contains height changes over time
        temporal_url = "https://storage.googleapis.com/open-buildings-data/v3/temporal_s2_level_4_gzip"

        # Similar process as above but for temporal data
        # This would include building height changes over time
        pass

def main():
    downloader = OpenBuildingsDownloader()

    print("Starting Open Buildings data download for South India...")
    buildings_df = downloader.download_buildings_data()

    if not buildings_df.empty:
        print(f"Successfully downloaded {len(buildings_df)} buildings")
        print("Columns:", buildings_df.columns.tolist())
        print("Sample data:")
        print(buildings_df.head())
    else:
        print("No data downloaded. Check your internet connection and try again.")

if __name__ == "__main__":
    main()

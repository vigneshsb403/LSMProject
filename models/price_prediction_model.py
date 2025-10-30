#!/usr/bin/env python3
"""
Machine Learning model for real estate price prediction based on building characteristics
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import classification_report, accuracy_score, mean_squared_error, r2_score
import xgboost as xgb
import joblib
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

class PricePredictionModel:
    def __init__(self, model_dir="models"):
        self.model_dir = Path(model_dir)
        self.model_dir.mkdir(exist_ok=True)
        self.scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
        self.model = None
        self.price_regressor = None
        self.price_scaler = StandardScaler()

    def create_synthetic_training_data(self):
        """
        Create synthetic training data combining building, population, and pollution features
        In a real scenario, this would be actual historical real estate data
        """
        print("Creating synthetic training dataset...")

        # Load collected data
        buildings_path = Path("data/south_india_buildings.parquet")
        population_path = Path("data/population_density.csv")
        pollution_path = Path("data/pollution_data.csv")

        # Create synthetic data if real data not available
        np.random.seed(42)
        n_samples = 10000

        # Generate synthetic features
        data = {
            'building_height': np.random.uniform(5, 50, n_samples),  # meters
            'population_density': np.random.choice([2000, 4000, 6000, 8000, 10000, 12000], n_samples),
            'pollution_level': np.random.choice(['good', 'moderate', 'unhealthy_sensitive', 'unhealthy'], n_samples),
            'current_price': np.random.uniform(2000, 15000, n_samples),  # price per sq ft
            'location_lat': np.random.uniform(8, 15, n_samples),  # South India latitude range
            'location_lon': np.random.uniform(74, 80, n_samples),  # South India longitude range
            'building_age': np.random.uniform(0, 30, n_samples),  # years
            'area': np.random.uniform(500, 5000, n_samples),  # sq ft
        }

        df = pd.DataFrame(data)

        # Create target variable: price growth (1 = will grow, 0 = won't grow)
        # Based on domain knowledge and feature relationships
        growth_probability = self._calculate_growth_probability(df)
        df['price_growth'] = np.random.binomial(1, growth_probability, n_samples)

        return df

    def _calculate_growth_probability(self, df):
        """
        Calculate probability of price growth based on features
        This is a simplified model based on real estate domain knowledge
        """
        prob = 0.5  # base probability

        # Higher population density increases growth probability
        prob += (df['population_density'] - 2000) / 10000 * 0.2

        # Lower pollution increases growth probability
        pollution_score = df['pollution_level'].map({
            'good': 0.15,
            'moderate': 0.1,
            'unhealthy_sensitive': 0.05,
            'unhealthy': -0.05
        })
        prob += pollution_score

        # Building height factor (taller buildings in good areas tend to appreciate)
        height_factor = np.where(df['building_height'] > 20, 0.1, -0.05)
        prob += height_factor

        # Location factor (certain latitudes/longitudes are premium)
        location_factor = np.where(
            (df['location_lat'].between(12, 14)) & (df['location_lon'].between(77, 79)),
            0.15,  # Bangalore area
            0.05
        )
        prob += location_factor

        # Building age factor (newer buildings tend to grow more)
        age_factor = np.where(df['building_age'] < 10, 0.1, -0.05)
        prob += age_factor

        return np.clip(prob, 0.1, 0.9)

    def preprocess_data(self, df):
        """Preprocess the data for model training"""
        print("Preprocessing data...")

        # Encode categorical variables
        df['pollution_encoded'] = self.label_encoder.fit_transform(df['pollution_level'])

        # Select features for model
        feature_columns = [
            'building_height', 'population_density', 'pollution_encoded',
            'current_price', 'location_lat', 'location_lon',
            'building_age', 'area'
        ]

        X = df[feature_columns]
        y = df['price_growth']

        # Scale numerical features
        X_scaled = pd.DataFrame(
            self.scaler.fit_transform(X),
            columns=X.columns
        )

        return X_scaled, y

    def train_model(self, X, y):
        """Train the price prediction model"""
        print("Training model...")

        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )

        # Train XGBoost model (better for complex relationships)
        self.model = xgb.XGBClassifier(
            n_estimators=100,
            max_depth=6,
            learning_rate=0.1,
            random_state=42,
            eval_metric='logloss'
        )

        self.model.fit(X_train, y_train)

        # Evaluate model
        y_pred = self.model.predict(X_test)
        print("Model Performance:")
        print(f"Accuracy: {accuracy_score(y_test, y_pred):.3f}")
        print("\nClassification Report:")
        print(classification_report(y_test, y_pred))

        # Save model
        model_path = self.model_dir / "price_growth_model.pkl"
        joblib.dump(self.model, model_path)
        print(f"Model saved to {model_path}")

        # Save preprocessing objects
        scaler_path = self.model_dir / "scaler.pkl"
        joblib.dump(self.scaler, scaler_path)

        encoder_path = self.model_dir / "label_encoder.pkl"
        joblib.dump(self.label_encoder, encoder_path)

        return self.model

    def predict_price_growth(self, features):
        """
        Predict if property price will grow

        Args:
            features (dict): Dictionary containing:
                - building_height: float (meters)
                - population_density: int (persons/sq km)
                - pollution_level: str ('good', 'moderate', 'unhealthy_sensitive', 'unhealthy')
                - current_price: float (price per sq ft)
                - location_lat: float
                - location_lon: float
                - building_age: float (years)
                - area: float (sq ft)
        """
        if self.model is None:
            # Load saved model
            model_path = self.model_dir / "price_growth_model.pkl"
            if model_path.exists():
                self.model = joblib.load(model_path)
                self.scaler = joblib.load(self.model_dir / "scaler.pkl")
                self.label_encoder = joblib.load(self.model_dir / "label_encoder.pkl")
            else:
                raise ValueError("Model not found. Please train the model first.")

        # Prepare input data
        input_df = pd.DataFrame([features])

        # Encode pollution level
        input_df['pollution_encoded'] = self.label_encoder.transform(input_df['pollution_level'])

        # Select and scale features
        feature_columns = [
            'building_height', 'population_density', 'pollution_encoded',
            'current_price', 'location_lat', 'location_lon',
            'building_age', 'area'
        ]

        X_input = input_df[feature_columns]
        X_scaled = self.scaler.transform(X_input)

        # Make prediction
        prediction = self.model.predict(X_scaled)[0]
        probability = self.model.predict_proba(X_scaled)[0]

        return {
            'price_growth': bool(prediction),
            'confidence': float(max(probability)),
            'probabilities': {
                'growth': float(probability[1]),
                'no_growth': float(probability[0])
            }
        }

    def train_price_regressor(self, df):
        """Train a regression model to predict actual land price"""
        print("Training land price regression model...")
        
        df_copy = df.copy()
        if not hasattr(self.label_encoder, 'classes_') or len(self.label_encoder.classes_) == 0:
            self.label_encoder.fit(df_copy['pollution_level'])
        df_copy['pollution_encoded'] = self.label_encoder.transform(df_copy['pollution_level'])
        
        feature_columns = [
            'building_height', 'population_density', 'pollution_encoded',
            'location_lat', 'location_lon', 'building_age', 'area'
        ]
        
        X = df_copy[feature_columns]
        y = df_copy['current_price']
        
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        X_train_scaled = pd.DataFrame(
            self.price_scaler.fit_transform(X_train),
            columns=X_train.columns
        )
        X_test_scaled = pd.DataFrame(
            self.price_scaler.transform(X_test),
            columns=X_test.columns
        )
        
        self.price_regressor = xgb.XGBRegressor(
            n_estimators=100,
            max_depth=6,
            learning_rate=0.1,
            random_state=42
        )
        
        self.price_regressor.fit(X_train_scaled, y_train)
        
        y_pred = self.price_regressor.predict(X_test_scaled)
        r2 = r2_score(y_test, y_pred)
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        
        print(f"Price Regression Model Performance:")
        print(f"R² Score: {r2:.3f}")
        print(f"RMSE: {rmse:.2f}")
        
        model_path = self.model_dir / "land_price_regressor.pkl"
        joblib.dump(self.price_regressor, model_path)
        
        scaler_path = self.model_dir / "price_scaler.pkl"
        joblib.dump(self.price_scaler, scaler_path)
        
        return self.price_regressor

    def predict_land_price(self, features):
        """
        Predict actual land price per sq ft using all available features
        
        Args:
            features (dict): Dictionary containing:
                - building_height: float (meters) - from latest_mean_m
                - population_density: int (persons/sq km)
                - pollution_level: str ('good', 'moderate', 'unhealthy_sensitive', 'unhealthy')
                - aqi: int (Air Quality Index)
                - location_lat: float
                - location_lon: float
                - building_trend: str ('increasing', 'decreasing', 'stable') - optional
                - building_age: float (years) - optional, defaults to 10
                - area: float (sq ft) - optional, defaults to 1000
        """
        if self.price_regressor is None:
            model_path = self.model_dir / "land_price_regressor.pkl"
            if model_path.exists():
                self.price_regressor = joblib.load(model_path)
                self.price_scaler = joblib.load(self.model_dir / "price_scaler.pkl")
                encoder_path = self.model_dir / "label_encoder.pkl"
                if encoder_path.exists():
                    self.label_encoder = joblib.load(encoder_path)
                if not hasattr(self.label_encoder, 'classes_') or len(self.label_encoder.classes_) == 0:
                    self.label_encoder.fit(['good', 'moderate', 'unhealthy_sensitive', 'unhealthy'])
            else:
                df = self.create_synthetic_training_data()
                self.train_price_regressor(df)
        
        input_features = features.copy()
        
        building_height = input_features.get('building_height', 15.0)
        population_density = input_features.get('population_density', 5000)
        pollution_level = input_features.get('pollution_level', 'moderate')
        location_lat = input_features.get('location_lat', 12.9716)
        location_lon = input_features.get('location_lon', 77.5946)
        building_age = input_features.get('building_age', 10.0)
        area = input_features.get('area', 1000.0)
        aqi = input_features.get('aqi', 50)
        building_trend = input_features.get('building_trend', 'stable')
        
        pollution_encoded = self.label_encoder.transform([pollution_level])[0]
        
        trend_multiplier = {
            'increasing': 1.15,
            'stable': 1.0,
            'decreasing': 0.9,
            'unknown': 1.0
        }.get(building_trend, 1.0)
        
        input_df = pd.DataFrame([{
            'building_height': building_height,
            'population_density': population_density,
            'pollution_encoded': pollution_encoded,
            'location_lat': location_lat,
            'location_lon': location_lon,
            'building_age': building_age,
            'area': area
        }])
        
        X_scaled = self.price_scaler.transform(input_df)
        predicted_price = self.price_regressor.predict(X_scaled)[0]
        
        predicted_price *= trend_multiplier
        
        predicted_price = max(500, min(50000, predicted_price))
        
        avg_price_per_sqft = 5000
        buy_threshold = avg_price_per_sqft * 0.85
        
        should_buy = predicted_price <= buy_threshold
        
        recommendation = "BUY" if should_buy else "DON'T BUY"
        reason = (
            f"Predicted price (₹{predicted_price:.0f}/sq ft) is below market average"
            if should_buy
            else f"Predicted price (₹{predicted_price:.0f}/sq ft) is above market average"
        )
        
        return {
            'predicted_price_per_sqft': float(predicted_price),
            'recommendation': recommendation,
            'reason': reason,
            'should_buy': should_buy
        }

def main():
    model = PricePredictionModel()

    # Create and train model
    df = model.create_synthetic_training_data()
    X, y = model.preprocess_data(df)
    trained_model = model.train_model(X, y)

    # Test prediction
    test_features = {
        'building_height': 25.0,
        'population_density': 8000,
        'pollution_level': 'moderate',
        'current_price': 5000.0,
        'location_lat': 12.9716,
        'location_lon': 77.5946,
        'building_age': 5.0,
        'area': 1200.0
    }

    result = model.predict_price_growth(test_features)
    print("\nTest Prediction:")
    print(f"Price will grow: {result['price_growth']}")
    print(f"Confidence: {result['confidence']:.3f}")
    print(f"Growth probability: {result['probabilities']['growth']:.3f}")

if __name__ == "__main__":
    main()

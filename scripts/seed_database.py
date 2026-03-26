"""
Seed the database with sample drivers and orders for demo/testing.

Uses locations around Kanpur (near HBTU) for realistic demo.
"""

import sys
import os
import random

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.database import SessionLocal, engine, Base
from app.models.driver import Driver
from app.models.order import Order
from ml_engine.seed_data import generate_random_point

# Kanpur landmarks for realistic addresses
KANPUR_LOCATIONS = [
    {"name": "HBTU Campus", "lat": 26.4499, "lng": 80.3319},
    {"name": "Kanpur Central Station", "lat": 26.4535, "lng": 80.3507},
    {"name": "Z Square Mall", "lat": 26.4605, "lng": 80.3498},
    {"name": "Phool Bagh", "lat": 26.4609, "lng": 80.3295},
    {"name": "Moti Jheel", "lat": 26.4603, "lng": 80.3163},
    {"name": "Nawabganj", "lat": 26.4484, "lng": 80.3423},
    {"name": "Swaroop Nagar", "lat": 26.4700, "lng": 80.3400},
    {"name": "Kidwai Nagar", "lat": 26.4400, "lng": 80.3600},
    {"name": "Govind Nagar", "lat": 26.4700, "lng": 80.3100},
    {"name": "Kakadeo", "lat": 26.4800, "lng": 80.3200},
    {"name": "Shastri Nagar", "lat": 26.4650, "lng": 80.3050},
    {"name": "Civil Lines", "lat": 26.4550, "lng": 80.3150},
    {"name": "Arya Nagar", "lat": 26.4480, "lng": 80.3250},
    {"name": "Harsh Nagar", "lat": 26.4750, "lng": 80.3350},
    {"name": "Kalyanpur", "lat": 26.4850, "lng": 80.2900},
]

SAMPLE_DRIVERS = [
    {"name": "Rahul Sharma", "email": "rahul@ecoroute.dev", "vehicle_type": "van", "phone": "9876543210"},
    {"name": "Priya Singh", "email": "priya@ecoroute.dev", "vehicle_type": "bike", "phone": "9876543211"},
    {"name": "Amit Kumar", "email": "amit@ecoroute.dev", "vehicle_type": "truck", "phone": "9876543212"},
    {"name": "Neha Gupta", "email": "neha@ecoroute.dev", "vehicle_type": "van", "phone": "9876543213"},
    {"name": "Vikram Patel", "email": "vikram@ecoroute.dev", "vehicle_type": "bike", "phone": "9876543214"},
]

CUSTOMER_NAMES = [
    "Arun Verma", "Sita Devi", "Mohit Agarwal", "Kavita Mishra",
    "Deepak Tiwari", "Aarti Pandey", "Suresh Yadav", "Meena Joshi",
    "Ravi Dubey", "Pooja Saxena", "Manoj Srivastava", "Anita Bajpai",
]


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # Clear existing data
        db.query(Order).delete()
        db.query(Driver).delete()
        db.commit()

        # Seed drivers with locations around Kanpur
        print("Seeding drivers...")
        for d in SAMPLE_DRIVERS:
            loc = random.choice(KANPUR_LOCATIONS)
            driver = Driver(
                name=d["name"],
                email=d["email"],
                phone=d["phone"],
                vehicle_type=d["vehicle_type"],
                current_lat=loc["lat"] + random.uniform(-0.005, 0.005),
                current_lng=loc["lng"] + random.uniform(-0.005, 0.005),
                is_active=True,
            )
            db.add(driver)
            print(f"  + {driver.name} ({driver.vehicle_type}) at {loc['name']}")

        # Seed orders
        print("\nSeeding orders...")
        for i in range(15):
            pickup = random.choice(KANPUR_LOCATIONS)
            dropoff = random.choice([l for l in KANPUR_LOCATIONS if l != pickup])
            customer = random.choice(CUSTOMER_NAMES)

            order = Order(
                customer_name=customer,
                customer_phone=f"98765{random.randint(10000, 99999)}",
                pickup_address=f"{pickup['name']}, Kanpur",
                pickup_lat=pickup["lat"] + random.uniform(-0.003, 0.003),
                pickup_lng=pickup["lng"] + random.uniform(-0.003, 0.003),
                dropoff_address=f"{dropoff['name']}, Kanpur",
                dropoff_lat=dropoff["lat"] + random.uniform(-0.003, 0.003),
                dropoff_lng=dropoff["lng"] + random.uniform(-0.003, 0.003),
                package_weight_kg=round(random.uniform(0.5, 25.0), 1),
                priority=random.choice([0, 0, 0, 1, 2]),  # Mostly normal
                status="pending",
            )
            db.add(order)
            print(f"  + Order {i+1}: {pickup['name']} -> {dropoff['name']} ({customer})")

        db.commit()
        print(f"\nDone! Seeded {len(SAMPLE_DRIVERS)} drivers and 15 orders.")

    finally:
        db.close()


if __name__ == "__main__":
    seed()

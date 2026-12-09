import os
import sys

# Ensure repository root is on Python sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import random
from datetime import datetime, timedelta
from backend.database import SessionLocal, init_db
from backend.models import User, Business, Offer, Review, SearchLog, ViewLog, OfferClick
from backend.ml.sentiment_analyzer import sentiment_analyzer

def seed_database():
    print("Initializing database schema...")
    init_db()
    db = SessionLocal()

    # If already seeded with demo accounts, skip re-seeding
    existing_admin = db.query(User).filter(User.email == 'admin@demo.com').first()
    if existing_admin:
        print("Database already contains seed data. Skipping seed.")
        db.close()
        return

    print("Seeding users (Admin, Owners, Customers)...")

    # 1. Primary Users
    admin_user = User(
        name="System Administrator",
        email="admin@demo.com",
        role="admin",
        phone="+91 98801 12345",
        address="RNSIT Campus, Channasandra, Bengaluru",
        is_active=True
    )
    admin_user.set_password("Password123!")
    db.add(admin_user)

    # Primary demo owner (R. Swati)
    demo_owner = User(
        name="R. Swati (Owner)",
        email="rswati1206@gmail.com",
        role="business_owner",
        phone="+91 98450 67890",
        address="12th Cross, Ideal Homes, RR Nagar, Bengaluru",
        is_active=True
    )
    demo_owner.set_password("Password123!")
    db.add(demo_owner)

    # Alias owner for owner@demo.com compatibility
    alias_owner = User(
        name="Vikram Rao",
        email="owner@demo.com",
        role="business_owner",
        phone="+91 98450 67890",
        address="12th Cross, Ideal Homes, RR Nagar, Bengaluru",
        is_active=True
    )
    alias_owner.set_password("Password123!")
    db.add(alias_owner)

    # Primary demo customer (R. Swati)
    demo_customer = User(
        name="R. Swati (Customer)",
        email="rswati1206@gmail.com",
        role="customer",
        phone="+91 99001 23456",
        address="BEML Layout, RR Nagar, Bengaluru",
        is_active=True
    )
    demo_customer.set_password("Password123!")
    db.add(demo_customer)

    # Alias customer for customer@demo.com compatibility
    alias_customer = User(
        name="Priya Sharma",
        email="customer@demo.com",
        role="customer",
        phone="+91 99001 23456",
        address="BEML Layout, RR Nagar, Bengaluru",
        is_active=True
    )
    alias_customer.set_password("Password123!")
    db.add(alias_customer)

    # Additional owners
    owner_accounts = [demo_owner]
    extra_owners_data = [
        ("Ananya Hegde", "ananya@organicmart.com", "+91 98451 11223", "Kengeri Satellite Town, Bengaluru"),
        ("Rahul Deshmukh", "rahul@glowspa.com", "+91 98452 22334", "Banashankari 3rd Stage, Bengaluru"),
        ("Sunita Patil", "sunita@freshfarm.com", "+91 98453 33445", "Jayanagar 4th Block, Bengaluru"),
        ("Mohammed Arif", "arif@techcare.com", "+91 98454 44556", "RR Nagar Central, Bengaluru"),
        ("Kavita Menon", "kavita@ironcore.com", "+91 98455 55667", "Channasandra, Bengaluru"),
        ("Siddharth Verma", "siddharth@brewbake.com", "+91 98456 66778", "Koramangala 5th Block, Bengaluru"),
        ("Deepak Shenoy", "deepak@udupi.com", "+91 98457 77889", "Uttarahalli Main Road, Bengaluru")
    ]

    for name, email, phone, addr in extra_owners_data:
        o = User(name=name, email=email, role="business_owner", phone=phone, address=addr, is_active=True)
        o.set_password("Password123!")
        db.add(o)
        owner_accounts.append(o)

    # Additional customers for realistic reviews
    customer_accounts = [demo_customer]
    extra_customers_data = [
        ("Arjun Nair", "arjun.nair@gmail.com"),
        ("Sneha Kulkarni", "sneha.k@gmail.com"),
        ("Rohan Gupta", "rohan.g@yahoo.com"),
        ("Meera Iyer", "meera.iyer@outlook.com"),
        ("Karthik Bhat", "karthik.bhat@gmail.com"),
        ("Pooja Reddy", "pooja.reddy@gmail.com"),
        ("Divya Patel", "divya.p@gmail.com")
    ]
    for name, email in extra_customers_data:
        c = User(name=name, email=email, role="customer", is_active=True)
        c.set_password("Password123!")
        db.add(c)
        customer_accounts.append(c)

    db.commit()

    print("Seeding 16 realistic Bengaluru local businesses...")
    # Curated real, operating Bengaluru businesses retrieved from OpenStreetMap (Nominatim)
    # Only listings with verified OSM names, coordinates, and street addresses are included.
    # Unverified phone/website/hours fields are left as None rather than guessed.
    businesses_data = [
        # 1. RR Vatika (OSM node/14081850869) - Primary demo owner's business
        {
            "owner": demo_owner,
            "name": "RR Vatika",
            "category": "Restaurants & Cafes",
            "description": "Verified OpenStreetMap listing (node/14081850869). Vegetarian restaurant in Rajarajeshwari Nagar serving Indian, Chinese, and Punjabi cuisines.",
            "address": "9th Main Road, Ideal Homes Layout, Rajarajeshwari Nagar (560098)",
            "city": "Bengaluru",
            "lat": 12.9260169,
            "lon": 77.5178701,
            "phone": "+91 74834 59117",
            "email": None,
            "website": "https://www.instagram.com/rrvatika",
            "opening_hours": "Mo-Su 12:00-22:30",
            "image": "https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=800&q=80",
            "tags": "vegetarian, indian, chinese, punjabi, rr nagar, osm-verified"
        },
        # 2. Vidyarthi Bhavan (OSM node/4447135317)
        {
            "owner": owner_accounts[7],
            "name": "Vidyarthi Bhavan",
            "category": "Restaurants & Cafes",
            "description": "Verified OpenStreetMap listing (node/4447135317). Iconic heritage vegetarian regional breakfast restaurant in Gandhi Bazaar, Basavanagudi.",
            "address": "32, Gandhi Bazaar Main Road, Basavanagudi (560004)",
            "city": "Bengaluru",
            "lat": 12.9450065,
            "lon": 77.5714721,
            "phone": "+91 80 2667 7588",
            "email": None,
            "website": "https://vidyarthibhavan.in",
            "opening_hours": "Mo-Th 06:30-11:30, 14:00-20:00; Sa-Su 06:30-12:00, 14:30-20:00",
            "image": "https://images.unsplash.com/photo-1589301760014-d929f3979dbc?auto=format&fit=crop&w=800&q=80",
            "tags": "south indian, vegetarian, dosa, basavanagudi, heritage, osm-verified"
        },
        # 3. Now Boarding Cafe (OSM node/10244979164)
        {
            "owner": owner_accounts[6],
            "name": "Now Boarding Cafe",
            "category": "Restaurants & Cafes",
            "description": "Verified OpenStreetMap listing (node/10244979164). Specialty neighborhood cafe in Jayanagar 3rd Block, Level 2.",
            "address": "68/150/4, 9th Main Road, Jayanagar 3rd Block, Yediyuru (560011)",
            "city": "Bengaluru",
            "lat": 12.9338482,
            "lon": 77.5837728,
            "phone": "+91 96635 68855",
            "email": "nowboardingcafe@gmail.com",
            "website": "https://linktr.ee/nowboardingcafe",
            "opening_hours": "Tu-Su 12:00-23:00",
            "image": "https://images.unsplash.com/photo-1554118811-1e0d58224f24?auto=format&fit=crop&w=800&q=80",
            "tags": "cafe, jayanagar, hangout, beverages, osm-verified"
        },
        # 4. Mavalli Tiffin Rooms / MTR (OSM node/429833271)
        {
            "owner": owner_accounts[0],
            "name": "Mavalli Tiffin Rooms (MTR)",
            "category": "Restaurants & Cafes",
            "description": "Verified OpenStreetMap listing (node/429833271). Historic Bengaluru restaurant founded in 1924 on Lalbagh Road.",
            "address": "14, Lalbagh Road, Shanti Nagar (560027)",
            "city": "Bengaluru",
            "lat": 12.9551683,
            "lon": 77.5855225,
            "phone": "+91 80 2222 0022",
            "email": None,
            "website": "https://www.mavallitiffinrooms.com/",
            "opening_hours": "Tu-Su 06:30-11:00, 12:30-21:00",
            "image": "https://images.unsplash.com/photo-1626777552726-4a6b54c97e46?auto=format&fit=crop&w=800&q=80",
            "tags": "south indian, heritage, tiffin, filter coffee, lalbagh, osm-verified"
        },
        # 5. Reliance Fresh Subramanyapura (OSM node/1471920977)
        {
            "owner": owner_accounts[1],
            "name": "Reliance Fresh (Dr. Vishnuvardhan Rd)",
            "category": "Grocery & Supermarket",
            "description": "Verified OpenStreetMap listing (node/1471920977). Neighborhood supermarket along Dr. Vishnuvardhan Road offering fresh produce and daily groceries.",
            "address": "Dr. Vishnuvardhan Road, Subramanyapura (560061)",
            "city": "Bengaluru",
            "lat": 12.9070482,
            "lon": 77.5457118,
            "phone": None,
            "email": None,
            "website": None,
            "opening_hours": None,
            "image": "https://images.unsplash.com/photo-1542838132-92c53300491e?auto=format&fit=crop&w=800&q=80",
            "tags": "supermarket, grocery, produce, subramanyapura, osm-verified"
        },
        # 6. Ten Ten Nimma Supermarket (OSM node/2125941074)
        {
            "owner": owner_accounts[3],
            "name": "Ten Ten Nimma Supermarket",
            "category": "Grocery & Supermarket",
            "description": "Verified OpenStreetMap listing (node/2125941074). Everyday provisions and neighborhood supermarket in Puttenahalli.",
            "address": "24th Main Road, Bank of Baroda Colony, Puttenahalli (560078)",
            "city": "Bengaluru",
            "lat": 12.8953157,
            "lon": 77.5863222,
            "phone": None,
            "email": None,
            "website": None,
            "opening_hours": None,
            "image": "https://images.unsplash.com/photo-1578916171728-46686eac8d58?auto=format&fit=crop&w=800&q=80",
            "tags": "supermarket, provisions, puttenahalli, grocery, osm-verified"
        },
        # 7. Naturals Salon RR Nagar (OSM node/13242935444)
        {
            "owner": owner_accounts[2],
            "name": "Naturals Salon (RR Nagar)",
            "category": "Salons & Spas",
            "description": "Verified OpenStreetMap listing (node/13242935444). Beauty and grooming salon located on Kenchenahalli Main Road, Ideal Homes Layout.",
            "address": "Kenchenahalli Main Road, Ideal Homes Layout, Rajarajeshwari Nagar (560098)",
            "city": "Bengaluru",
            "lat": 12.9300368,
            "lon": 77.5149474,
            "phone": None,
            "email": None,
            "website": None,
            "opening_hours": None,
            "image": "https://images.unsplash.com/photo-1560066984-138dadb4c035?auto=format&fit=crop&w=800&q=80",
            "tags": "salon, beauty, haircare, rr nagar, osm-verified"
        },
        # 8. Naturals Salon Chikkalasandra (OSM node/4545856994)
        {
            "owner": owner_accounts[2],
            "name": "Naturals Salon (Chikkalasandra)",
            "category": "Salons & Spas",
            "description": "Verified OpenStreetMap listing (node/4545856994). Beauty and wellness salon on Dr. Vishnuvardhan Road, Seven Hills Layout.",
            "address": "Dr. Vishnuvardhan Road, Seven Hills Layout, Chikkalasandra (560061)",
            "city": "Bengaluru",
            "lat": 12.9111811,
            "lon": 77.5517214,
            "phone": None,
            "email": None,
            "website": None,
            "opening_hours": None,
            "image": "https://images.unsplash.com/photo-1540555700478-4be289fbecef?auto=format&fit=crop&w=800&q=80",
            "tags": "salon, skincare, chikkalasandra, beauty, osm-verified"
        },
        # 9. Ambience Gym (OSM node/4547815816) - Features FIT2026 screenshot template offer
        {
            "owner": owner_accounts[5],
            "name": "Ambience Gym",
            "category": "Fitness & Gym",
            "description": "Verified OpenStreetMap listing (node/4547815816). Gymnasium and strength training studio located on Dr. Vishnuvardhan Road, Subramanyapura (Level 2).",
            "address": "Dr. Vishnuvardhan Road, Subramanyapura (560061)",
            "city": "Bengaluru",
            "lat": 12.9075342,
            "lon": 77.546873,
            "phone": None,
            "email": None,
            "website": None,
            "opening_hours": None,
            "image": "https://images.unsplash.com/photo-1534438327276-14e5300c3a48?auto=format&fit=crop&w=800&q=80",
            "tags": "gym, fitness, workout, strength, subramanyapura, osm-verified"
        },
        # 10. Muscle Tribes Gym (OSM node/4489771123)
        {
            "owner": owner_accounts[5],
            "name": "Muscle Tribes Gym",
            "category": "Fitness & Gym",
            "description": "Verified OpenStreetMap listing (node/4489771123). Sports and strength fitness centre in Kuvempu Nagar, BTM Layout (Level 1).",
            "address": "775, 16th Main Road, Kuvempu Nagar, BTM Layout (560076)",
            "city": "Bengaluru",
            "lat": 12.9141791,
            "lon": 77.6099441,
            "phone": "+91 74114 17447",
            "email": None,
            "website": None,
            "opening_hours": "05:30-22:00",
            "image": "https://images.unsplash.com/photo-1517836357463-d25dfeac3438?auto=format&fit=crop&w=800&q=80",
            "tags": "gym, fitness, training, btm layout, osm-verified"
        },
        # 11. Cromā Mysore Road (OSM node/11300154566)
        {
            "owner": owner_accounts[4],
            "name": "Cromā (Mysore Road)",
            "category": "Electronics & Repair",
            "description": "Verified OpenStreetMap listing (node/11300154566). Consumer electronics, laptops, appliances, and accessories showroom on Mysore Road.",
            "address": "Mysore Road, Pantarapalya, Bangarappa Nagara (560039)",
            "city": "Bengaluru",
            "lat": 12.9402157,
            "lon": 77.525289,
            "phone": None,
            "email": None,
            "website": None,
            "opening_hours": "Mo-Su 10:30-22:00",
            "image": "https://images.unsplash.com/photo-1597872200969-2b65d56bd16b?auto=format&fit=crop&w=800&q=80",
            "tags": "electronics, appliances, laptops, mysore road, osm-verified"
        },
        # 12. Mantra Multicuisine Restaurant (OSM node/4445170393)
        {
            "owner": owner_accounts[3],
            "name": "Mantra Multicuisine Restaurant",
            "category": "Restaurants & Cafes",
            "description": "Verified OpenStreetMap listing (node/4445170393). Indian multicuisine dining and takeaway spot along Outer Ring Road, Banashankari 2nd Stage.",
            "address": "224/Y, Outer Ring Road, Banashankari 2nd Stage (560085)",
            "city": "Bengaluru",
            "lat": 12.9235989,
            "lon": 77.5550354,
            "phone": "+91 99000 93379",
            "email": None,
            "website": None,
            "opening_hours": "10:30-22:30",
            "image": "https://images.unsplash.com/photo-1555396273-367ea4eb4db5?auto=format&fit=crop&w=800&q=80",
            "tags": "indian, restaurant, takeaway, banashankari, osm-verified"
        },
        # 13. Ayda Restaurant (OSM node/4445192190)
        {
            "owner": owner_accounts[1],
            "name": "Ayda Restaurant",
            "category": "Restaurants & Cafes",
            "description": "Verified OpenStreetMap listing (node/4445192190). Popular Indian restaurant opposite the BDA Complex in Banashankari 2nd Stage.",
            "address": "Opposite BDA Complex, 19th Main Road, Banashankari 2nd Stage (560070)",
            "city": "Bengaluru",
            "lat": 12.9247336,
            "lon": 77.565329,
            "phone": "080 42124293",
            "email": None,
            "website": None,
            "opening_hours": "11:30-23:00",
            "image": "https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=800&q=80",
            "tags": "indian, dining, banashankari, takeaway, osm-verified"
        },
        # 14. Reliance Fresh BTM Layout (OSM node/4489093093)
        {
            "owner": owner_accounts[2],
            "name": "Reliance Fresh (BTM Layout)",
            "category": "Grocery & Supermarket",
            "description": "Verified OpenStreetMap listing (node/4489093093). Full-service grocery and household supermarket in BHBCS Layout, BTM Layout.",
            "address": "55/373/2, Outer Ring Road, BHBCS Layout, BTM Layout (560076)",
            "city": "Bengaluru",
            "lat": 12.9164708,
            "lon": 77.6047081,
            "phone": "+91-80-4157-3392",
            "email": None,
            "website": None,
            "opening_hours": None,
            "image": "https://images.unsplash.com/photo-1604719312566-8912e9227c6a?auto=format&fit=crop&w=800&q=80",
            "tags": "supermarket, groceries, household, btm layout, osm-verified"
        },
        # 15. Sri Banashankari Nati Style (OSM node/4446992350)
        {
            "owner": owner_accounts[4],
            "name": "Sri Banashankari Nati Style",
            "category": "Restaurants & Cafes",
            "description": "Verified OpenStreetMap listing (node/4446992350). Regional Karnataka Nati-style lunch and dinner kitchen in Kadirenahalli.",
            "address": "19/1, Subramaniapura Road, Kadirenahalli (560070)",
            "city": "Bengaluru",
            "lat": 12.9152705,
            "lon": 77.5609497,
            "phone": "+91 97421 74293",
            "email": None,
            "website": None,
            "opening_hours": "12:00-16:00, 19:00-22:30",
            "image": "https://images.unsplash.com/photo-1534422298391-e4f8c172dddb?auto=format&fit=crop&w=800&q=80",
            "tags": "regional, nati style, kadirenahalli, lunch, osm-verified"
        },
        # 16. New Sri Banashankari Donne Biriyani Corner (OSM node/4446411830)
        {
            "owner": owner_accounts[0],
            "name": "New Sri Banashankari Donne Biriyani Corner",
            "category": "Restaurants & Cafes",
            "description": "Verified OpenStreetMap listing (node/4446411830). Regional Bengaluru Donne Biriyani house on 50 Feet Road, Hanumanthanagar.",
            "address": "544/14, Hanumantha Nagar Main Road / 50 Feet Road, Hanumanthanagar (560050)",
            "city": "Bengaluru",
            "lat": 12.9416198,
            "lon": 77.5573584,
            "phone": "+91 99455 50255",
            "email": None,
            "website": None,
            "opening_hours": "12:30-16:00, 19:00-22:00",
            "image": "https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?auto=format&fit=crop&w=800&q=80",
            "tags": "biriyani, regional, hanumanthanagar, takeaway, osm-verified"
        },
        # 17. SLV Bakery (OSM node/1472981411)
        {
            "owner": owner_accounts[7],
            "name": "SLV Bakery",
            "category": "Bakery & Sweets",
            "description": "Verified OpenStreetMap listing (node/1472981411). Local neighborhood bakery in Banashankari 1st Stage.",
            "address": "1st Cross Road, Banashankari 1st Stage, Ashoka Nagara (560050)",
            "city": "Bengaluru",
            "lat": 12.9348901,
            "lon": 77.5607820,
            "phone": None,
            "email": None,
            "website": None,
            "opening_hours": None,
            "image": "https://images.unsplash.com/photo-1599785209707-a456fc1337bb?auto=format&fit=crop&w=800&q=80",
            "tags": "bakery, snacks, banashankari, bread, osm-verified"
        },
        # 18. Gururaya Bakery (OSM node/7174826821)
        {
            "owner": owner_accounts[6],
            "name": "Gururaya Bakery",
            "category": "Bakery & Sweets",
            "description": "Verified OpenStreetMap listing (node/7174826821). Traditional baked goods and snacks on 24th Cross Road, Banashankari 2nd Stage.",
            "address": "24th Cross Road, Banashankari 2nd Stage (560070)",
            "city": "Bengaluru",
            "lat": 12.9238436,
            "lon": 77.5688918,
            "phone": None,
            "email": None,
            "website": None,
            "opening_hours": None,
            "image": "https://images.unsplash.com/photo-1509440159596-0249088772ff?auto=format&fit=crop&w=800&q=80",
            "tags": "bakery, pastries, banashankari, osm-verified"
        },
        # 19. Gold's Gym Ashokanagar (OSM node/4489717014)
        {
            "owner": owner_accounts[5],
            "name": "Gold's Gym (Convent Road)",
            "category": "Fitness & Gym",
            "description": "Verified OpenStreetMap listing (node/4489717014). Full-facility gymnasium on Convent Road, Shanthala Nagar.",
            "address": "No 2, Convent Road, Shanthala Nagar, Ashokanagar (560025)",
            "city": "Bengaluru",
            "lat": 12.9665378,
            "lon": 77.6037676,
            "phone": "8041477626",
            "email": None,
            "website": None,
            "opening_hours": "06:00-22:00",
            "image": "https://images.unsplash.com/photo-1540497077202-7c8a3999166f?auto=format&fit=crop&w=800&q=80",
            "tags": "gym, fitness, weights, cardio, ashokanagar, osm-verified"
        },
        # 20. L.J. Iyengar's Bakery (OSM node/5304601995)
        {
            "owner": owner_accounts[0],
            "name": "L.J. Iyengar's Bakery",
            "category": "Bakery & Sweets",
            "description": "Verified OpenStreetMap listing (node/5304601995). Classic Bengaluru Iyengar bakery on 80 Feet Road, Girinagar.",
            "address": "80 Feet Road, Girinagar, Ashoka Nagara (560050)",
            "city": "Bengaluru",
            "lat": 12.9388733,
            "lon": 77.5526901,
            "phone": None,
            "email": None,
            "website": None,
            "opening_hours": None,
            "image": "https://images.unsplash.com/photo-1555507036-ab1f4038808a?auto=format&fit=crop&w=800&q=80",
            "tags": "bakery, iyengar, snacks, girinagar, osm-verified"
        }
    ]

    seeded_businesses = []
    for b_info in businesses_data:
        b = Business(
            owner_id=b_info["owner"].id,
            name=b_info["name"],
            category=b_info["category"],
            description=b_info["description"],
            address=b_info["address"],
            city=b_info["city"],
            latitude=b_info["lat"],
            longitude=b_info["lon"],
            phone=b_info["phone"],
            email=b_info["email"],
            website=b_info["website"],
            opening_hours=b_info["opening_hours"],
            image_url=b_info["image"],
            tags=b_info["tags"],
            is_approved=True,
            is_suspended=False
        )
        db.add(b)
        seeded_businesses.append(b)

    db.commit()

    print("Seeding promotional offers and upcoming local events...")
    now = datetime.utcnow()
    two_weeks_ago = now - timedelta(days=14)
    next_month = now + timedelta(days=30)
    next_two_months = now + timedelta(days=60)

    # Offers for primary demo business ("RR Vatika")
    bistro = seeded_businesses[0]
    db.add(Offer(
        business_id=bistro.id,
        title="Family Veg Thali & North Indian Dinner Combo: 20% Off",
        description="Enjoy freshly prepared Punjabi curries, tandoori rotis, and Indo-Chinese starters with family & friends in RR Nagar.",
        discount_code="RRVATIKA20",
        discount_percent=20.0,
        start_date=two_weeks_ago,
        end_date=next_month,
        is_event=False,
        banner_url="https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=800&q=80",
        is_active=True,
        clicks_count=48
    ))
    db.add(Offer(
        business_id=bistro.id,
        title="Weekend Community Food & Chaats Evening",
        description="Join neighbors in Ideal Homes Layout this weekend for special festival thalis and warm filter beverages.",
        discount_code="RRWEEKEND",
        discount_percent=10.0,
        start_date=now - timedelta(days=2),
        end_date=now + timedelta(days=10),
        is_event=True,
        banner_url="https://images.unsplash.com/photo-1511671782779-c97d3d27a1d4?auto=format&fit=crop&w=800&q=80",
        is_active=True,
        clicks_count=32
    ))
    db.add(Offer(
        business_id=bistro.id,
        title="Weekday Executive Veg Lunch Thali Special @ ₹199",
        description="Quick midday vegetarian thali combo for students and professionals around Rajarajeshwari Nagar.",
        discount_code="RRLUNCH",
        discount_percent=15.0,
        start_date=two_weeks_ago,
        end_date=next_two_months,
        is_event=False,
        is_active=True,
        clicks_count=21
    ))

    # Offers for verified OpenStreetMap businesses
    offers_pool = [
        (1, "Classic Benne Masala Dosa + Filter Coffee Morning Special", "VBMORNING", 15.0, False, "Authentic heritage South Indian breakfast in Basavanagudi."),
        (2, "Buy Any Signature Craft Mocktail, Get 25% Off Appetizers", "BOARDING25", 25.0, False, "Evening cafe special at Jayanagar 3rd Block."),
        (4, "Fresh Produce & Pantry Staples Weekend Bundle — 15% Off", "FRESH15", 15.0, False, "Valid on fresh fruits, greens, and daily grocery essentials on Dr. Vishnuvardhan Road."),
        (6, "Hair Spa & Grooming Styling Package — Flat 30% Off", "NATURALS30", 30.0, False, "Available on weekdays at Ideal Homes Layout, RR Nagar."),
        (8, "1 Month Free on Annual Gym & Crossfit Membership", "FIT2026", 20.0, False, "Includes 2 complimentary personal trainer sessions and nutrition chart."),
        (10, "Laptop & Electronics Upgrade Festive Offer — Up to 20% Off", "CROMA20", 20.0, False, "Special pricing on selected accessories and computing gear at Mysore Road."),
        (11, "Family Multicuisine Dinner Combo — Flat 15% Off", "MANTRA15", 15.0, False, "Dine-in and takeaway special at Banashankari 2nd Stage."),
        (12, "Evening Indian Platter & Kebab Combo @ 20% Off", "AYDA20", 20.0, False, "Available daily after 6:00 PM opposite BDA Complex."),
        (13, "Monthly Grocery Basket Saver — Flat 15% Off on ₹999+", "BTM15", 15.0, False, "All household pantry essentials in BTM Layout."),
        (16, "Warm Bakery Tea-Time Box: Puffs & Pastries 20% Off", "SLV20", 20.0, False, "Freshly baked snacks every evening in Banashankari 1st Stage.")
    ]

    for b_idx, title, code, pct, is_ev, desc in offers_pool:
        if b_idx < len(seeded_businesses):
            target_b = seeded_businesses[b_idx]
            db.add(Offer(
                business_id=target_b.id,
                title=title,
                description=desc,
                discount_code=code,
                discount_percent=pct,
                start_date=two_weeks_ago,
                end_date=next_month,
                is_event=is_ev,
                is_active=True,
                clicks_count=random.randint(12, 60)
            ))

    db.commit()

    print("Seeding customer reviews with ML sentiment classification...")
    # Sample reviews mapped cleanly to verified OpenStreetMap businesses
    sample_reviews = [
        # Reviews for RR Vatika (index 0)
        (bistro.id, 0, 5, "Great vegetarian family dining in RR Nagar!", "Delicious North Indian curries and fresh tandoori rotis on 9th Main Road. Friendly staff and neat ambience!"),
        (bistro.id, 1, 5, "Clean vegetarian menu and tasty starters", "Consistent food quality across Indian and Chinese dishes. Very convenient neighborhood location in Ideal Homes Layout."),
        (bistro.id, 2, 4, "Good family dinner spot, busy on weekends", "Wonderful variety of vegetarian dishes and reasonable prices. Slightly crowded on Saturday evening."),
        (bistro.id, 3, 5, "Favorite veg restaurant around Ideal Homes", "Quick table service and generous portions. Highly recommend for family dinners."),
        (bistro.id, 4, 2, "Slow service during Sunday rush", "Food tasted fine, though waiting time on Sunday evening was longer than expected."),
        (bistro.id, 5, 5, "Warm hospitality and wholesome meals", "Great paneer dishes and clean dining area. Will definitely visit again!"),
        (bistro.id, 6, 4, "Reliable neighborhood veg spot", "Tasty food and hygienic kitchen standards."),

        # Reviews for Vidyarthi Bhavan (index 1)
        (seeded_businesses[1].id, 1, 5, "Legendary crispy masala dosa", "Iconic taste in Basavanagudi! The crispy dosa and rich chutney remain unmatched."),
        (seeded_businesses[1].id, 2, 5, "Authentic heritage breakfast favorite", "Unbeatable filter coffee and warm traditional service in Gandhi Bazaar."),
        (seeded_businesses[1].id, 3, 3, "Long weekend queue", "Delicious food, but expect a wait during Sunday morning rush hours."),

        # Reviews for Reliance Fresh Dr. Vishnuvardhan Rd (index 4)
        (seeded_businesses[4].id, 0, 5, "Convenient daily produce stop", "Well-stocked neighborhood supermarket for morning vegetables and dairy."),
        (seeded_businesses[4].id, 2, 5, "Quick billing and good staples", "Clean aisles and reliable fresh produce selection."),
        (seeded_businesses[4].id, 4, 2, "Evening billing queue was slow", "Good inventory but only one counter was open during peak evening rush."),

        # Reviews for Naturals Salon RR Nagar (index 6)
        (seeded_businesses[6].id, 1, 5, "Great haircut and styling experience", "Courteous stylists and very hygienic grooming station in RR Nagar."),
        (seeded_businesses[6].id, 3, 4, "Clean salon and helpful staff", "Easy to locate on Kenchenahalli Main Road with solid grooming services."),
        (seeded_businesses[6].id, 5, 1, "Had to wait past appointment slot", "Quality service once seated, but scheduling ran 25 minutes late."),

        # Reviews for Ambience Gym (index 8)
        (seeded_businesses[8].id, 0, 5, "Great strength training setup on Dr. Vishnuvardhan Rd", "Solid free weights, friendly workout community, and convenient Subramanyapura location."),
        (seeded_businesses[8].id, 2, 4, "Energetic gym atmosphere", "Good weights and functional space on the second floor."),

        # Reviews for Cromā Mysore Road (index 10)
        (seeded_businesses[10].id, 1, 5, "Helpful staff for laptop comparison", "Clean showroom on Mysore Road with wide range of laptops and appliances."),
        (seeded_businesses[10].id, 3, 2, "Accessory was out of stock", "Good store layout, though the specific adapter I needed was unavailable.")
    ]

    for b_id, cust_idx, rating, title, comment in sample_reviews:
        cust = customer_accounts[cust_idx % len(customer_accounts)]
        analysis = sentiment_analyzer.analyze(comment)
        
        # Consistent label
        sent = "positive" if rating >= 4 else ("negative" if rating <= 2 else analysis["sentiment"])
        score = analysis["confidence"]

        # Spread timestamps over past 20 days
        days_ago = random.randint(1, 20)
        review_time = now - timedelta(days=days_ago, hours=random.randint(1, 10))

        rev = Review(
            business_id=b_id,
            user_id=cust.id,
            rating=rating,
            title=title,
            comment=comment,
            sentiment=sent,
            sentiment_score=score,
            is_flagged=False,
            is_hidden=False,
            created_at=review_time
        )
        db.add(rev)

    db.commit()

    print("Seeding search logs and view logs to power demand analytics and heatmaps...")
    categories_list = [
        "Restaurants & Cafes", "Grocery & Supermarket", "Salons & Spas", 
        "Fitness & Gym", "Electronics & Repair", 
        "Retail & Fashion", "Bakery & Sweets"
    ]
    popular_queries = [
        ("rooftop cafe", "Restaurants & Cafes"),
        ("masala dosa", "Restaurants & Cafes"),
        ("italian pasta", "Restaurants & Cafes"),
        ("organic vegetables", "Grocery & Supermarket"),
        ("hair salon haircut", "Salons & Spas"),
        ("crossfit gym", "Fitness & Gym"),
        ("laptop repair", "Electronics & Repair"),
        ("artisan coffee", "Restaurants & Cafes"),
        ("farm fresh dairy", "Grocery & Supermarket"),
        ("mysore silk saree", "Retail & Fashion"),
        ("sourdough bread", "Bakery & Sweets"),
        ("filter coffee", "Restaurants & Cafes")
    ]

    # Generate 350 search logs over past 14 days with realistic hour distributions:
    # Evening (5pm - 9pm) highest, Lunch (12pm - 2pm) medium, Morning (8am - 10am) medium, Night (11pm - 6am) low
    for _ in range(350):
        days_back = random.randint(0, 13)
        # Weighted hours
        hour_weights = [1, 1, 1, 1, 1, 2, 3, 5, 8, 9, 7, 8, 12, 13, 8, 7, 9, 14, 18, 20, 16, 12, 6, 2]
        hour = random.choices(range(24), weights=hour_weights)[0]
        minute = random.randint(0, 59)
        ts = datetime.combine(now.date() - timedelta(days=days_back), datetime.min.time()) + timedelta(hours=hour, minutes=minute)

        q_item = random.choice(popular_queries)
        c_user = random.choice(customer_accounts)

        db.add(SearchLog(
            user_id=c_user.id if random.random() > 0.25 else None,
            query=q_item[0],
            category=q_item[1],
            latitude=12.8988 + random.uniform(-0.02, 0.02),
            longitude=77.5186 + random.uniform(-0.02, 0.02),
            timestamp=ts,
            hour_of_day=hour,
            day_of_week=ts.weekday()
        ))

    # Generate 450 view logs for businesses over past 14 days (with heavy view concentration on bistro)
    for _ in range(450):
        days_back = random.randint(0, 13)
        hour_weights = [1, 1, 1, 1, 1, 2, 4, 6, 8, 10, 8, 9, 14, 15, 9, 8, 11, 16, 22, 24, 18, 12, 5, 2]
        hour = random.choices(range(24), weights=hour_weights)[0]
        minute = random.randint(0, 59)
        ts = datetime.combine(now.date() - timedelta(days=days_back), datetime.min.time()) + timedelta(hours=hour, minutes=minute)

        # 40% probability for the bistro to ensure rich owner dashboard data
        if random.random() < 0.40:
            target_business = bistro
        else:
            target_business = random.choice(seeded_businesses)

        c_user = random.choice(customer_accounts)
        db.add(ViewLog(
            business_id=target_business.id,
            user_id=c_user.id if random.random() > 0.3 else None,
            timestamp=ts,
            hour_of_day=hour,
            day_of_week=ts.weekday()
        ))

    db.commit()
    db.close()
    print("Database seeding completed successfully!")

if __name__ == '__main__':
    seed_database()

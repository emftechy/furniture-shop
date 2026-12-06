"""Add sample categories and products. Safe to run more than once.

Run from the project root:  python -m scripts.seed
"""
from sqlalchemy import select

from app import models  # noqa: F401
from app.database import Base, SessionLocal, engine
from app.models import Category, Product
from app.utils import slugify

CATEGORIES = {
    "Desks": "Standing, corner and home office desks.",
    "Office Chairs": "Ergonomic chairs for long working days.",
    "Bookcases and Shelving": "Storage that keeps a workspace tidy.",
    "Sofas": "Comfortable seating for the living room.",
    "Tables": "Dining, coffee and side tables.",
    "Beds": "Bed frames in a range of sizes.",
}

# (name, category, price in pence, stock, material, colour, width, depth, height, description)
PRODUCTS = [
    ("Oak Standing Desk 140cm", "Desks", 32900, 12, "Solid oak", "Natural oak", 140, 70, 125,
     "Electric height-adjustable desk with a solid oak top and a quiet dual-motor frame."),
    ("Compact Home Office Desk", "Desks", 12900, 25, "Engineered wood", "White", 100, 50, 75,
     "Space-saving desk with a cable tidy slot, ideal for small rooms."),
    ("L-Shaped Corner Desk", "Desks", 18900, 10, "Engineered wood", "Walnut", 160, 120, 75,
     "Generous corner workspace with room for two monitors and a laptop."),
    ("Executive Desk with Drawers", "Desks", 42900, 5, "Veneer", "Dark walnut", 180, 80, 76,
     "Three-drawer executive desk with a lockable pedestal."),
    ("Ergonomic Mesh Office Chair", "Office Chairs", 15900, 30, "Mesh and nylon", "Black", 66, 66, 118,
     "Adjustable lumbar support, headrest and 3D armrests."),
    ("Leather Executive Chair", "Office Chairs", 24900, 8, "Faux leather", "Brown", 70, 70, 120,
     "High-back padded chair with a tilt lock and chrome base."),
    ("Five-Shelf Bookcase", "Bookcases and Shelving", 8900, 20, "Engineered wood", "Oak effect", 80, 30, 180,
     "Tall bookcase with adjustable shelves."),
    ("Industrial Ladder Shelf", "Bookcases and Shelving", 9900, 14, "Steel and wood", "Black and oak", 60, 35, 175,
     "Leaning ladder shelf with a steel frame."),
    ("Three-Seater Fabric Sofa", "Sofas", 59900, 4, "Fabric", "Grey", 210, 90, 85,
     "Deep-seat sofa with removable covers."),
    ("Round Coffee Table", "Tables", 7900, 18, "Solid pine", "Natural", 80, 80, 45,
     "Round coffee table with a lower shelf."),
    ("Extending Dining Table", "Tables", 39900, 6, "Solid oak", "Natural oak", 160, 90, 75,
     "Extends from 160cm to 220cm and seats up to eight."),
    ("Double Bed Frame", "Beds", 27900, 7, "Solid pine", "White", 150, 205, 95,
     "Sturdy double bed frame with a padded headboard."),
]


def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        categories = {}
        for name, description in CATEGORIES.items():
            category = db.scalar(select(Category).where(Category.name == name))
            if category is None:
                category = Category(name=name, slug=slugify(name), description=description)
                db.add(category)
                db.flush()
            categories[name] = category

        created = 0
        for name, cat, price, stock, material, colour, width, depth, height, description in PRODUCTS:
            slug = slugify(name)
            if db.scalar(select(Product).where(Product.slug == slug)):
                continue
            db.add(
                Product(
                    name=name, slug=slug, description=description, price_pence=price, stock=stock,
                    material=material, colour=colour, width_cm=width, depth_cm=depth, height_cm=height,
                    category_id=categories[cat].id,
                )
            )
            created += 1
        db.commit()
    print(f"Seed complete: {created} new product(s) added.")


if __name__ == "__main__":
    main()

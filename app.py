import os
from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from flask_mail import Mail, Message
from werkzeug.security import generate_password_hash, check_password_hash
import json


load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'kand uqsm pqkq vcgh')

# In-memory storage as fallback
users_storage = {}
products_storage = {}

# Initialize MongoDB availability flag
mongodb_available = False
users_collection = None
products_collection = None

# Try to connect to MongoDB, fallback to in-memory storage if not available
try:
    from pymongo import MongoClient
    from bson.objectid import ObjectId
    
    # MongoDB Configuration
    mongo_uri = os.environ.get('MONGO_URI', 'mongodb://localhost:27017/WASP')
    client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
    client.server_info()  # Will throw an exception if cannot connect
    db = client.WASP
    users_collection = db.users
    products_collection = db.products
    cart_collection = db.cart  # New cart collection
    recycle_collection = db.recycle_requests  # New recycle requests collection
    orders_collection = db.orders  # New orders collection
    login_history_collection = db.login_history  # New login history collection
    mongodb_available = True
    print("Successfully connected to MongoDB")
except Exception as e:
    print(f"Could not connect to MongoDB: {e}")
    print("Falling back to in-memory storage")

# Flask-Mail Configuration
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = os.environ.get('EMAIL_USER')
app.config['MAIL_PASSWORD'] = os.environ.get('EMAIL_PASS')
mail = Mail(app)

# Create sample water bottle data
def create_sample_data():
    global products_storage, users_storage, mongodb_available
    if mongodb_available and products_collection is not None and users_collection is not None:
        try:
            # Create admin user if it doesn't exist
            if not users_collection.find_one({'email': 'admin@example.com'}):
                from datetime import datetime
                admin_user = {
                    'name': 'Admin User',
                    'email': 'admin@example.com',
                    'password': generate_password_hash('admin123'),
                    'role': 'admin',
                    'created_at': datetime.now(),
                    'last_login': None
                }
                users_collection.insert_one(admin_user)
                print("Created default admin user (email: admin@example.com, password: admin123)")
            
            if products_collection.count_documents({}) == 0:
                # Curated collection of specific water bottle varieties
                water_bottle_varieties = [
                    "Distilled Water Bottle",
                    "Mineral Water Bottle",
                    "Spring Water Bottle",
                    "Purified Water Bottle",
                    "Alkaline Water Bottle",
                    "Electrolyte Water Bottle",
                    "Coconut Water Bottle",
                    "Flavored Water Bottle",
                    "Sparkling Water Bottle",
                    "Hydrogen Water Bottle",
                    "Oxygenated Water Bottle",
                    "Vitamin Water Bottle",
                    "Protein Water Bottle",
                    "Herbal Water Bottle",
                    "Infused Water Bottle",
                    "Filtered Water Bottle",
                    "Structured Water Bottle",
                    "Kangen Water Bottle",
                    "Glacial Water Bottle",
                    "Artesian Water Bottle",
                    "Deep Well Water Bottle",
                    "Mountain Spring Water Bottle",
                    "Ocean Water Bottle",
                    "Rain Water Bottle",
                    "Tap Water Bottle"
                ]
                
                sample_products = []
                for i in range(25):
                    product = {
                        "name": water_bottle_varieties[i],
                        "description": f"High-quality {water_bottle_varieties[i]} with advanced filtration system. Perfect for outdoor activities and daily hydration needs. Capacity: {500 + i*50}ml.",
                        "price": 15.99 + i*0.5,
                        "image_url": f"https://picsum.photos/id/{(i % 100) + 1}/300/300",
                        "features": [
                            "BPA Free",
                            "Insulated Design",
                            "Leak Proof",
                            "Ergonomic Handle",
                            "Easy Clean"
                        ],
                        "capacity": f"{500 + i*50}ml",
                        "material": "Stainless Steel" if i % 2 == 0 else "Glass",
                        "color": ["Blue", "Red", "Green", "Black", "Silver", "Purple", "Pink", "Orange", "Yellow", "White"][i % 10]
                    }
                    sample_products.append(product)
                products_collection.insert_many(sample_products)
                print(f"Created {len(sample_products)} sample products with specific water bottle varieties in MongoDB")
            else:
                # Check if existing products have image_url field
                products_without_images = products_collection.count_documents({"image_url": {"$exists": False}})
                if products_without_images > 0:
                    print(f"Found {products_without_images} products without image_url. Updating...")
                    # Update existing products to add image_url
                    products = products_collection.find({"image_url": {"$exists": False}})
                    for i, product in enumerate(products):
                        product_id = i + 1
                        products_collection.update_one(
                            {"_id": product["_id"]},
                            {"$set": {"image_url": f"https://picsum.photos/id/{(product_id % 100) + 1}/300/300"}}
                        )
                    print(f"Updated {products_without_images} products with Picsum image URLs")
                
                # Also update any products with the old image service
                products_with_old_images = products_collection.count_documents({"image_url": {"$regex": "bigcommerce.com|placehold.co|unsplash.com"}})
                if products_with_old_images > 0:
                    print(f"Found {products_with_old_images} products with old image URLs. Updating...")
                    products = products_collection.find({"image_url": {"$regex": "bigcommerce.com|placehold.co|unsplash.com"}})
                    for i, product in enumerate(products):
                        product_id = i + 1
                        products_collection.update_one(
                            {"_id": product["_id"]},
                            {"$set": {"image_url": f"https://picsum.photos/id/{(product_id % 100) + 1}/300/300"}}
                        )
                    print(f"Updated {products_with_old_images} products with Picsum image URLs")
        except Exception as e:
            print(f"Error initializing MongoDB data: {e}")
            mongodb_available = False
    else:
        # In-memory storage fallback
        # Create admin user if it doesn't exist
        admin_exists = any(user.get('email') == 'admin@example.com' for user in users_storage.values())
        if not admin_exists:
            admin_id = str(len(users_storage) + 1)
            admin_user = {
                'id': admin_id,
                'name': 'Admin User',
                'email': 'admin@example.com',
                'password': generate_password_hash('admin123'),
                'role': 'admin'
            }
            users_storage[admin_id] = admin_user
            print("Created default admin user (email: admin@example.com, password: admin123)")
        
        if len(products_storage) == 0:
            # Curated collection of specific water bottle varieties
            water_bottle_varieties = [
                "Distilled Water Bottle",
                "Mineral Water Bottle",
                "Spring Water Bottle",
                "Purified Water Bottle",
                "Alkaline Water Bottle",
                "Electrolyte Water Bottle",
                "Coconut Water Bottle",
                "Flavored Water Bottle",
                "Sparkling Water Bottle",
                "Hydrogen Water Bottle",
                "Oxygenated Water Bottle",
                "Vitamin Water Bottle",
                "Protein Water Bottle",
                "Herbal Water Bottle",
                "Infused Water Bottle",
                "Filtered Water Bottle",
                "Structured Water Bottle",
                "Kangen Water Bottle",
                "Glacial Water Bottle",
                "Artesian Water Bottle",
                "Deep Well Water Bottle",
                "Mountain Spring Water Bottle",
                "Ocean Water Bottle",
                "Rain Water Bottle",
                "Tap Water Bottle"
            ]
            
            sample_products = []
            for i in range(25):
                product = {
                    "id": str(len(products_storage) + i + 1),
                    "name": water_bottle_varieties[i],
                    "description": f"High-quality {water_bottle_varieties[i]} with advanced filtration system. Perfect for outdoor activities and daily hydration needs. Capacity: {500 + i*50}ml.",
                    "price": 15.99 + i*0.5,
                    "image_url": f"https://picsum.photos/id/{(i % 100) + 1}/300/300",
                    "features": [
                        "BPA Free",
                        "Insulated Design",
                        "Leak Proof",
                        "Ergonomic Handle",
                        "Easy Clean"
                    ],
                    "capacity": f"{500 + i*50}ml",
                    "material": "Stainless Steel" if i % 2 == 0 else "Glass",
                    "color": ["Blue", "Red", "Green", "Black", "Silver", "Purple", "Pink", "Orange", "Yellow", "White"][i % 10]
                }
                products_storage[str(len(products_storage) + i + 1)] = product
            print(f"Created {len(products_storage)} sample products with specific water bottle varieties in memory")
        else:
            # Check if existing products have image_url field
            products_without_images = sum(1 for p in products_storage.values() if "image_url" not in p)
            if products_without_images > 0:
                print(f"Found {products_without_images} products without image_url. Updating...")
                # Update existing products to add image_url
                for i, (pid, product) in enumerate(products_storage.items()):
                    product_id = i + 1
                    if "image_url" not in product:
                        products_storage[pid]["image_url"] = f"https://picsum.photos/id/{(product_id % 100) + 1}/300/300"
                print(f"Updated {products_without_images} products with Picsum image URLs")
            
            # Also update any products with the old image service
            products_with_old_images = sum(1 for p in products_storage.values() if "image_url" in p and ("bigcommerce.com" in p["image_url"] or "placehold.co" in p["image_url"] or "unsplash.com" in p["image_url"]))
            if products_with_old_images > 0:
                print(f"Found {products_with_old_images} products with old image URLs. Updating...")
                for i, (pid, product) in enumerate(products_storage.items()):
                    product_id = i + 1
                    if "image_url" in product and ("bigcommerce.com" in product["image_url"] or "placehold.co" in product["image_url"] or "unsplash.com" in product["image_url"]):
                        products_storage[pid]["image_url"] = f"https://picsum.photos/id/{(product_id % 100) + 1}/300/300"
                print(f"Updated {products_with_old_images} products with Picsum image URLs")

# Helper functions for in-memory storage
def find_user_by_email(email):
    for user in users_storage.values():
        if user['email'] == email:
            return user
    return None

def find_user_by_id(user_id):
    return users_storage.get(user_id)

def insert_user(user_data):
    user_id = str(len(users_storage) + 1)
    user_data['id'] = user_id
    # Set default role as 'user' if not specified
    if 'role' not in user_data:
        user_data['role'] = 'user'
    users_storage[user_id] = user_data
    return user_id

def update_user(user_id, update_data):
    if user_id in users_storage:
        users_storage[user_id].update(update_data)
        return True
    return False

def find_product_by_id(product_id):
    global mongodb_available
    if mongodb_available and products_collection is not None:
        try:
            from bson.objectid import ObjectId
            # Validate that product_id is a valid ObjectId string
            if not ObjectId.is_valid(product_id):
                return None
            product = products_collection.find_one({'_id': ObjectId(product_id)})
            if product:
                product['_id'] = str(product['_id'])
            return product
        except Exception as e:
            print(f"Error fetching product from MongoDB: {e}")
            return None
    else:
        return products_storage.get(product_id)

def get_all_products():
    global mongodb_available
    if mongodb_available and products_collection is not None:
        try:
            products = list(products_collection.find())
            # Convert ObjectId to string for JSON serialization
            for product in products:
                product['_id'] = str(product['_id'])
            return products
        except Exception as e:
            print(f"Error fetching products from MongoDB: {e}")
            return []
    else:
        return list(products_storage.values())

def insert_product(product_data):
    global mongodb_available
    if mongodb_available and products_collection is not None:
        try:
            result = products_collection.insert_one(product_data)
            return str(result.inserted_id)
        except Exception as e:
            print(f"Error inserting product to MongoDB: {e}")
            return None
    else:
        product_id = str(len(products_storage) + 1)
        product_data['id'] = product_id
        products_storage[product_id] = product_data
        return product_id

def update_product(product_id, update_data):
    global mongodb_available
    if mongodb_available and products_collection is not None:
        try:
            from bson.objectid import ObjectId
            # Validate that product_id is a valid ObjectId string
            if not ObjectId.is_valid(product_id):
                print(f"Invalid ObjectId: {product_id}")
                return False
            
            # Convert string ID to ObjectId
            object_id = ObjectId(product_id)
            
            # Check if the product exists before updating
            existing_product = products_collection.find_one({'_id': object_id})
            if not existing_product:
                print(f"Product not found with ID: {product_id}")
                return False
            
            print(f"Updating product with ID: {product_id}")
            print(f"Update data: {update_data}")
            
            # Remove any fields that shouldn't be updated
            if '_id' in update_data:
                del update_data['_id']
            # Also remove product_id field if it exists (it's not a product field)
            if 'product_id' in update_data:
                del update_data['product_id']
            
            result = products_collection.update_one(
                {'_id': object_id},
                {'$set': update_data}
            )
            
            print(f"Matched count: {result.matched_count}")
            print(f"Modified count: {result.modified_count}")
            # Return True if at least one document was matched (found)
            return result.matched_count > 0
        except Exception as e:
            print(f"Error updating product in MongoDB: {e}")
            import traceback
            traceback.print_exc()
            return False
    else:
        # For in-memory storage, we need to check if the product exists
        if product_id in products_storage:
            # Remove any fields that shouldn't be updated
            if '_id' in update_data:
                del update_data['_id']
            elif 'id' in update_data:
                del update_data['id']
            # Also remove product_id field if it exists (it's not a product field)
            if 'product_id' in update_data:
                del update_data['product_id']
                
            products_storage[product_id].update(update_data)
            return True
        return False

def delete_product(product_id):
    global mongodb_available
    if mongodb_available and products_collection is not None:
        try:
            from bson.objectid import ObjectId
            # Validate that product_id is a valid ObjectId string
            if not ObjectId.is_valid(product_id):
                return False
            result = products_collection.delete_one({'_id': ObjectId(product_id)})
            return result.deleted_count > 0
        except Exception as e:
            print(f"Error deleting product from MongoDB: {e}")
            return False
    else:
        if product_id in products_storage:
            del products_storage[product_id]
            return True
        return False

# Helper functions for cart functionality
def get_user_cart(user_id):
    """Get user's cart from MongoDB or session"""
    global mongodb_available, cart_collection
    if mongodb_available and cart_collection is not None:
        try:
            from bson.objectid import ObjectId
            # Try to find existing cart for user
            cart_record = cart_collection.find_one({'user_id': user_id})
            if cart_record:
                return cart_record.get('items', [])
            else:
                # Return empty cart if none exists
                return []
        except Exception as e:
            print(f"Error fetching user cart from MongoDB: {e}")
    
    # Fallback to session-based cart
    return session.get('cart', [])

def save_user_cart(user_id, cart_items):
    """Save user's cart to MongoDB or session"""
    global mongodb_available, cart_collection
    if mongodb_available and cart_collection is not None:
        try:
            from bson.objectid import ObjectId
            # Update or create cart record for user
            cart_collection.update_one(
                {'user_id': user_id},
                {'$set': {'items': cart_items, 'user_id': user_id}},
                upsert=True
            )
        except Exception as e:
            print(f"Error saving user cart to MongoDB: {e}")
    
    # Also save to session as backup
    session['cart'] = cart_items

def add_to_cart_mongodb(user_id, product_id, quantity=1):
    """Add product to user's cart in MongoDB"""
    global mongodb_available, cart_collection, products_collection
    if mongodb_available and cart_collection is not None and products_collection is not None:
        try:
            from bson.objectid import ObjectId
            
            print(f"add_to_cart_mongodb called with user_id: {user_id}, product_id: {product_id}, quantity: {quantity}")
            
            # Validate product exists
            if not ObjectId.is_valid(product_id):
                print(f"Invalid product ID: {product_id}")
                return {'success': False, 'error': 'Invalid product ID'}
            
            product = products_collection.find_one({'_id': ObjectId(product_id)})
            if not product:
                print(f"Product not found with ID: {product_id}")
                return {'success': False, 'error': 'Product not found'}
            
            print(f"Found product: {product.get('name', 'Unknown')}")
            
            # Get current cart
            cart_record = cart_collection.find_one({'user_id': user_id})
            cart_items = cart_record.get('items', []) if cart_record else []
            
            print(f"Current cart items: {len(cart_items)}")
            
            # Check if product already in cart
            product_found = False
            for item in cart_items:
                if item['product_id'] == product_id:
                    item['quantity'] += quantity
                    product_found = True
                    print(f"Updated quantity for existing product to: {item['quantity']}")
                    break
            
            # If not found, add new item with complete product information
            if not product_found:
                # Store complete product information in cart
                # Create a copy of all product fields, excluding the _id field
                cart_item = {key: value for key, value in product.items() if key != '_id'}
                # Add the product_id field and quantity
                cart_item['product_id'] = product_id
                cart_item['quantity'] = quantity
                cart_items.append(cart_item)
                print(f"Added new product to cart: {cart_item.get('name', 'Unknown')}")
            
            # Save updated cart
            cart_collection.update_one(
                {'user_id': user_id},
                {'$set': {'items': cart_items, 'user_id': user_id}},
                upsert=True
            )
            
            print(f"Saved cart with {len(cart_items)} items")
            
            return {
                'success': True,
                'message': 'Product added to cart',
                'cart_count': len(cart_items)
            }
        except Exception as e:
            print(f"Error adding to cart in MongoDB: {e}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'error': 'Failed to add product to cart'}
    else:
        return {'success': False, 'error': 'Database not available'}

def remove_from_cart_mongodb(user_id, product_id):
    """Remove product from user's cart in MongoDB"""
    global mongodb_available, cart_collection
    if mongodb_available and cart_collection is not None:
        try:
            from bson.objectid import ObjectId
            
            # Get current cart
            cart_record = cart_collection.find_one({'user_id': user_id})
            cart_items = cart_record.get('items', []) if cart_record else []
            
            # Remove item from cart
            cart_items = [item for item in cart_items if item['product_id'] != product_id]
            
            # Save updated cart
            cart_collection.update_one(
                {'user_id': user_id},
                {'$set': {'items': cart_items, 'user_id': user_id}},
                upsert=True
            )
            
            return {
                'success': True,
                'message': 'Product removed from cart',
                'cart_count': len(cart_items)
            }
        except Exception as e:
            print(f"Error removing from cart in MongoDB: {e}")
            return {'success': False, 'error': 'Failed to remove product from cart'}
    else:
        return {'success': False, 'error': 'Database not available'}

def update_cart_item_mongodb(user_id, product_id, quantity):
    """Update product quantity in user's cart in MongoDB"""
    global mongodb_available, cart_collection
    if mongodb_available and cart_collection is not None:
        try:
            from bson.objectid import ObjectId
            
            # Get current cart
            cart_record = cart_collection.find_one({'user_id': user_id})
            cart_items = cart_record.get('items', []) if cart_record else []
            
            # Update item quantity
            item_found = False
            for item in cart_items:
                if item['product_id'] == product_id:
                    if quantity <= 0:
                        # Remove item if quantity is 0 or less
                        cart_items = [i for i in cart_items if i['product_id'] != product_id]
                    else:
                        item['quantity'] = quantity
                    item_found = True
                    break
            
            # Save updated cart
            cart_collection.update_one(
                {'user_id': user_id},
                {'$set': {'items': cart_items, 'user_id': user_id}},
                upsert=True
            )
            
            # Calculate totals
            total_items = sum(item['quantity'] for item in cart_items)
            total_price = sum(item['price'] * item['quantity'] for item in cart_items)
            
            return {
                'success': True,
                'message': 'Cart updated',
                'cart_count': len(cart_items),
                'total_items': total_items,
                'total_price': round(total_price, 2)
            }
        except Exception as e:
            print(f"Error updating cart in MongoDB: {e}")
            return {'success': False, 'error': 'Failed to update cart'}
    else:
        return {'success': False, 'error': 'Database not available'}

def get_cart_summary_mongodb(user_id):
    """Get cart summary from MongoDB"""
    global mongodb_available, cart_collection
    if mongodb_available and cart_collection is not None:
        try:
            from bson.objectid import ObjectId
            
            print(f"get_cart_summary_mongodb called with user_id: {user_id}")
            
            # Get current cart
            cart_record = cart_collection.find_one({'user_id': user_id})
            print(f"Cart record found: {cart_record is not None}")
            
            cart_items = cart_record.get('items', []) if cart_record else []
            print(f"Cart items: {len(cart_items)}")
            
            # Calculate totals
            total_items = sum(item['quantity'] for item in cart_items)
            total_price = sum(item['price'] * item['quantity'] for item in cart_items)
            
            result = {
                'success': True,
                'cart_items': cart_items,
                'total_items': total_items,
                'total_price': round(total_price, 2)
            }
            
            print(f"Cart summary result: {result}")
            return result
        except Exception as e:
            print(f"Error fetching cart summary from MongoDB: {e}")
            return {'success': False, 'error': 'Failed to fetch cart'}
    else:
        return {'success': False, 'error': 'Database not available'}

def clear_cart_mongodb(user_id):
    """Clear user's cart in MongoDB"""
    global mongodb_available, cart_collection
    if mongodb_available and cart_collection is not None:
        try:
            from bson.objectid import ObjectId
            
            # Clear cart
            cart_collection.delete_one({'user_id': user_id})
            
            return {
                'success': True,
                'message': 'Cart cleared'
            }
        except Exception as e:
            print(f"Error clearing cart in MongoDB: {e}")
            return {'success': False, 'error': 'Failed to clear cart'}
    else:
        return {'success': False, 'error': 'Database not available'}

# New routes for cart functionality
@app.route('/api/cart/add', methods=['POST'])
def add_to_cart():
    if 'user_id' not in session:
        print("Error: User not in session")
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        data = request.get_json()
        product_id = data.get('product_id')
        quantity = data.get('quantity', 1)
        
        print(f"Adding to cart - User ID: {session['user_id']}, Product ID: {product_id}, Quantity: {quantity}")
        
        if not product_id:
            print("Error: Product ID is required")
            return jsonify({'error': 'Product ID is required'}), 400
        
        # Add to cart using MongoDB
        result = add_to_cart_mongodb(session['user_id'], product_id, quantity)
        print(f"Add to cart result: {result}")
        
        if result['success']:
            return jsonify(result)
        else:
            print(f"Error adding to cart: {result['error']}")
            return jsonify({'error': result['error']}), 400
            
    except Exception as e:
        print(f"Error adding to cart: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': 'Failed to add product to cart'}), 500

@app.route('/api/cart/remove', methods=['POST'])
def remove_from_cart():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        data = request.get_json()
        product_id = data.get('product_id')
        
        if not product_id:
            return jsonify({'error': 'Product ID is required'}), 400
        
        # Remove from cart using MongoDB
        result = remove_from_cart_mongodb(session['user_id'], product_id)
        
        if result['success']:
            return jsonify(result)
        else:
            return jsonify({'error': result['error']}), 400
            
    except Exception as e:
        print(f"Error removing from cart: {e}")
        return jsonify({'error': 'Failed to remove product from cart'}), 500

@app.route('/api/cart/update', methods=['POST'])
def update_cart():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        data = request.get_json()
        product_id = data.get('product_id')
        quantity = data.get('quantity')
        
        if not product_id or quantity is None:
            return jsonify({'error': 'Product ID and quantity are required'}), 400
        
        # Update cart using MongoDB
        result = update_cart_item_mongodb(session['user_id'], product_id, quantity)
        
        if result['success']:
            return jsonify(result)
        else:
            return jsonify({'error': result['error']}), 400
            
    except Exception as e:
        print(f"Error updating cart: {e}")
        return jsonify({'error': 'Failed to update cart'}), 500

        return jsonify({'error': 'Failed to remove product from cart'}), 500

@app.route('/api/cart')
def get_cart():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        # Get cart summary using MongoDB
        result = get_cart_summary_mongodb(session['user_id'])
        
        if result['success']:
            return jsonify(result)
        else:
            return jsonify({'error': result['error']}), 400
            
    except Exception as e:
        print(f"Error fetching cart: {e}")
        return jsonify({'error': 'Failed to fetch cart'}), 500

@app.route('/cart')
def cart_page():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Redirect admin users to admin panel
    if session.get('user_role') == 'admin':
        return redirect(url_for('admin'))
    
    try:
        # Get cart summary using MongoDB
        result = get_cart_summary_mongodb(session['user_id'])
        
        if result['success']:
            return render_template('cart.html', 
                                 cart_items=result['cart_items'],
                                 total_items=result['total_items'],
                                 total_price=result['total_price'])
        else:
            return render_template('cart.html', error=result['error'])
    except Exception as e:
        print(f"Error fetching cart: {e}")
        return render_template('cart.html', error='Failed to fetch cart')

# Routes
@app.route('/')
def index():
    if 'user_id' in session:
        # Check if user is admin
        if session.get('user_role') == 'admin':
            return redirect(url_for('admin'))
        else:
            return redirect(url_for('home'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':

        email = request.form['email']
        password = request.form['password']
        # Check if trying to login as admin
        is_admin = request.form.get('is_admin') == 'on'
        
        if mongodb_available and users_collection is not None:
            try:
                user = users_collection.find_one({'email': email})
                if user and check_password_hash(user['password'], password):
                    # Record last login time in user document
                    try:
                        from datetime import datetime
                        users_collection.update_one(
                            {'_id': user['_id']},
                            {'$set': {'last_login': datetime.now()}}
                        )
                    except Exception as e:
                        print(f"Error updating last login time: {e}")
                    
                    # Check if user is admin when admin login is requested
                    if is_admin and user.get('role') != 'admin':
                        return render_template('login.html', error='Invalid admin credentials')
                    elif is_admin and user.get('role') == 'admin':
                        session['user_id'] = str(user['_id'])
                        session['user_name'] = user['name']
                        session['user_role'] = user.get('role', 'user')
                        return redirect(url_for('admin'))
                    else:
                        session['user_id'] = str(user['_id'])
                        session['user_name'] = user['name']
                        session['user_role'] = user.get('role', 'user')
                        return redirect(url_for('home'))
            except Exception as e:
                print(f"Error during login: {e}")
        else:
            user = find_user_by_email(email)
            if user and check_password_hash(user['password'], password):
                # Record login time (in-memory fallback)
                # Note: In-memory storage doesn't persist login history
                
                # Check if user is admin when admin login is requested
                if is_admin and user.get('role') != 'admin':
                    return render_template('login.html', error='Invalid admin credentials')
                elif is_admin and user.get('role') == 'admin':
                    session['user_id'] = user['id']
                    session['user_name'] = user['name']
                    session['user_role'] = user.get('role', 'user')
                    return redirect(url_for('admin'))
                else:
                    session['user_id'] = user['id']
                    session['user_name'] = user['name']
                    session['user_role'] = user.get('role', 'user')
                    return redirect(url_for('home'))
        
        return render_template('login.html', error='Invalid credentials')
    
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        # Check if signing up as admin (this would typically be restricted)
        is_admin = request.form.get('is_admin') == 'on'
        
        if mongodb_available and users_collection is not None:
            try:
                # Check if user already exists
                if users_collection.find_one({'email': email}):
                    return render_template('signup.html', error='Email already registered')
                
                # Hash password and save user
                from datetime import datetime
                hashed_password = generate_password_hash(password)
                user_data = {
                    'name': name,
                    'email': email,
                    'password': hashed_password,
                    'role': 'admin' if is_admin else 'user',  # Set role based on checkbox
                    'created_at': datetime.now(),
                    'last_login': None
                }
                result = users_collection.insert_one(user_data)
                
                # Send welcome email
                try:
                    msg = Message('Welcome to Water Bottle Store!',
                                  sender=os.environ.get('EMAIL_USER'),
                                  recipients=[email])
                    msg.body = f"Hi {name},\n\nWelcome to our Water Bottle Store! We're excited to have you as a member.\n\nBest regards,\nThe Team"
                    mail.send(msg)
                except Exception as e:
                    print(f"Failed to send email: {e}")
                
                session['user_id'] = str(result.inserted_id)
                session['user_name'] = name
                session['user_role'] = 'admin' if is_admin else 'user'
                
                if is_admin:
                    return redirect(url_for('admin'))
                else:
                    return redirect(url_for('home'))
            except Exception as e:
                print(f"Error during signup: {e}")
                return render_template('signup.html', error='An error occurred during registration')
        else:
            # Check if user already exists
            if find_user_by_email(email):
                return render_template('signup.html', error='Email already registered')
            
            # Hash password and save user
            hashed_password = generate_password_hash(password)
            user_data = {
                'name': name,
                'email': email,
                'password': hashed_password,
                'role': 'admin' if is_admin else 'user'  # Set role based on checkbox
            }
            user_id = insert_user(user_data)
            
            # Send welcome email
            try:
                msg = Message('Welcome to Water Bottle Store!',
                              sender=os.environ.get('EMAIL_USER'),
                              recipients=[email])
                msg.body = f"Hi {name},\n\nWelcome to our Water Bottle Store! We're excited to have you as a member.\n\nBest regards,\nThe Team"
                mail.send(msg)
            except Exception as e:
                print(f"Failed to send email: {e}")
            
            session['user_id'] = user_id
            session['user_name'] = name
            session['user_role'] = 'admin' if is_admin else 'user'
            
            if is_admin:
                return redirect(url_for('admin'))
            else:
                return redirect(url_for('home'))
    
    return render_template('signup.html')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('user_name', None)
    session.pop('user_role', None)
    return redirect(url_for('login'))

@app.route('/home')
def home():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Redirect admin users to admin panel
    if session.get('user_role') == 'admin':
        return redirect(url_for('admin'))
    
    try:
        # Get all products
        products = get_all_products()
        return render_template('home.html', products=products, mongodb_available=mongodb_available)
    except Exception as e:
        print(f"Error fetching products: {e}")
        return render_template('home.html', products=[], error="Failed to load products")

@app.route('/product/<product_id>')
def product_detail(product_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Redirect admin users to admin panel
    if session.get('user_role') == 'admin':
        return redirect(url_for('admin'))
    
    try:
        product = find_product_by_id(product_id)
        if product:
            return render_template('product_detail.html', product=product)
        else:
            return render_template('product_detail.html', error="Product not found")
    except Exception as e:
        print(f"Error fetching product: {e}")
        return render_template('product_detail.html', error="Failed to load product details")

@app.route('/profile')
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Redirect admin users to admin panel
    if session.get('user_role') == 'admin':
        return redirect(url_for('admin'))
    
    # Get user data to pass to template
    user = None
    try:
        if mongodb_available and users_collection is not None:
            try:
                from bson.objectid import ObjectId
                # Ensure session['user_id'] is a string before converting to ObjectId
                user_id = session['user_id']
                if isinstance(user_id, bytes):
                    user_id = user_id.decode('utf-8')
                
                # Validate that user_id is a valid ObjectId string
                if not ObjectId.is_valid(user_id):
                    return render_template('profile.html', error='Invalid user ID')
                
                user = users_collection.find_one({'_id': ObjectId(user_id)})
                if user:
                    # Convert ObjectId to string for JSON serialization
                    user['_id'] = str(user['_id'])
            except Exception as e:
                print(f"Error fetching user profile from MongoDB: {e}")
                return render_template('profile.html', error='Failed to load user profile')
        else:
            user = find_user_by_id(session['user_id'])
    except Exception as e:
        print(f"Error fetching user profile: {e}")
        return render_template('profile.html', error='Failed to load user profile')
    
    return render_template('profile.html', user=user)

@app.route('/recycle')
def recycle():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Redirect admin users to admin panel
    if session.get('user_role') == 'admin':
        return redirect(url_for('admin'))
    
    return render_template('recycle.html')

@app.route('/api/products')
def api_products():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    # Check if user is admin
    if session.get('user_role') == 'admin':
        return jsonify({'error': 'Admins cannot access this API'}), 403
    
    try:
        products = get_all_products()
        return jsonify(products)
    except Exception as e:
        print(f"Error fetching products: {e}")
        return jsonify({'error': 'Failed to load products'}), 500

@app.route('/api/product/<product_id>')
def api_product_detail(product_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    # Allow admins to access this API for editing products
    is_admin = session.get('user_role') == 'admin'
    
    try:
        product = find_product_by_id(product_id)
        if product:
            return jsonify(product)
        else:
            return jsonify({'error': 'Product not found'}), 404
    except Exception as e:
        print(f"Error fetching product: {e}")
        return jsonify({'error': 'Failed to load product details'}), 500

@app.route('/api/user/profile')
def api_user_profile():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    # Check if user is admin
    if session.get('user_role') == 'admin':
        return jsonify({'error': 'Admins cannot access this API'}), 403
    
    try:
        if mongodb_available and users_collection is not None:
            try:
                from bson.objectid import ObjectId
                # Ensure session['user_id'] is a string before converting to ObjectId
                user_id = session['user_id']
                if isinstance(user_id, bytes):
                    user_id = user_id.decode('utf-8')
                
                # Validate that user_id is a valid ObjectId string
                if not ObjectId.is_valid(user_id):
                    return jsonify({'error': 'Invalid user ID'}), 400
                
                user = users_collection.find_one({'_id': ObjectId(user_id)})
                if user:
                    # Remove password from response
                    user_data = {
                        '_id': str(user['_id']),
                        'name': user['name'],
                        'email': user['email']
                    }
                    return jsonify(user_data)
                else:
                    return jsonify({'error': 'User not found'}), 404
            except Exception as e:
                print(f"Error fetching user profile from MongoDB: {e}")
                return jsonify({'error': 'Failed to load user profile'}), 500
        else:
            user = find_user_by_id(session['user_id'])
            if user:
                # Remove password from response
                user_data = {
                    'id': user['id'],
                    'name': user['name'],
                    'email': user['email']
                }
                return jsonify(user_data)
            else:
                return jsonify({'error': 'User not found'}), 404
    except Exception as e:
        print(f"Error fetching user profile: {e}")
        return jsonify({'error': 'Failed to load user profile'}), 500

@app.route('/api/user/profile', methods=['PUT'])
def api_update_user_profile():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    # Check if user is admin
    if session.get('user_role') == 'admin':
        return jsonify({'error': 'Admins cannot access this API'}), 403
    
    try:
        data = request.get_json()
        
        if mongodb_available and users_collection is not None:
            try:
                from bson.objectid import ObjectId
                # Ensure session['user_id'] is a string before converting to ObjectId
                user_id = session['user_id']
                if isinstance(user_id, bytes):
                    user_id = user_id.decode('utf-8')
                
                # Validate that user_id is a valid ObjectId string
                if not ObjectId.is_valid(user_id):
                    return jsonify({'error': 'Invalid user ID'}), 400
                
                # Prepare update data
                update_data = {}
                if 'name' in data:
                    update_data['name'] = data['name']
                if 'email' in data:
                    update_data['email'] = data['email']
                if 'password' in data and data['password']:
                    update_data['password'] = generate_password_hash(data['password'])
                
                # Update user
                result = users_collection.update_one(
                    {'_id': ObjectId(user_id)},
                    {'$set': update_data}
                )
                
                if result.modified_count > 0:
                    return jsonify({'success': True})
                else:
                    return jsonify({'error': 'No changes made'}), 400
            except Exception as e:
                print(f"Error updating user profile in MongoDB: {e}")
                return jsonify({'error': 'Failed to update user profile'}), 500
        else:
            # Prepare update data
            update_data = {}
            if 'name' in data:
                update_data['name'] = data['name']
            if 'email' in data:
                update_data['email'] = data['email']
            if 'password' in data and data['password']:
                update_data['password'] = generate_password_hash(data['password'])
            
            # Update user
            if update_user(session['user_id'], update_data):
                return jsonify({'success': True})
            else:
                return jsonify({'error': 'No changes made'}), 400
    except Exception as e:
        print(f"Error updating user profile: {e}")
        return jsonify({'error': 'Failed to update user profile'}), 500

@app.route('/api/user/logout', methods=['POST'])
def api_logout():
    try:
        session.pop('user_id', None)
        session.pop('user_name', None)
        session.pop('user_role', None)
        return jsonify({'success': True})
    except Exception as e:
        print(f"Error during logout: {e}")
        return jsonify({'error': 'Failed to logout'}), 500

@app.route('/admin')
def admin():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Check if user is admin
    if session.get('user_role') != 'admin':
        return redirect(url_for('home'))
    
    try:
        # Only admins can access this panel
        products = get_all_products()
        return render_template('admin.html', products=products, mongodb_available=mongodb_available)
    except Exception as e:
        print(f"Error fetching products for admin: {e}")
        return render_template('admin.html', products=[], error="Failed to load products")

@app.route('/admin/add_product', methods=['POST'])
def add_product():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    # Check if user is admin
    if session.get('user_role') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['name', 'description', 'price', 'image_url', 'capacity', 'material', 'color', 'features']
        for field in required_fields:
            if field not in data or not data[field]:
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        # Validate price is a number
        try:
            data['price'] = float(data['price'])
        except ValueError:
            return jsonify({'error': 'Price must be a valid number'}), 400
        
        # Validate features is a list or convert from comma-separated string
        if isinstance(data['features'], str):
            data['features'] = [f.strip() for f in data['features'].split(',') if f.strip()]
        elif not isinstance(data['features'], list):
            data['features'] = []
        
        product_id = insert_product(data)
        if product_id:
            return jsonify({'success': True, 'id': product_id})
        else:
            return jsonify({'error': 'Failed to add product'}), 500
    except Exception as e:
        print(f"Error adding product: {e}")
        return jsonify({'error': 'Failed to add product'}), 500

@app.route('/admin/update_product/<product_id>', methods=['PUT'])
def update_product_route(product_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    # Check if user is admin
    if session.get('user_role') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    try:
        data = request.get_json()
        
        # Validate price if provided
        if 'price' in data:
            try:
                data['price'] = float(data['price'])
            except ValueError:
                return jsonify({'error': 'Price must be a valid number'}), 400
        
        # Validate features if provided
        if 'features' in data:
            if isinstance(data['features'], str):
                data['features'] = [f.strip() for f in data['features'].split(',') if f.strip()]
            elif not isinstance(data['features'], list):
                data['features'] = []
        
        # Remove product_id from data if present (it's not a product field)
        if 'product_id' in data:
            del data['product_id']
        
        print(f"Attempting to update product {product_id} with data: {data}")
        update_result = update_product(product_id, data)
        print(f"Update result: {update_result}")
        
        if update_result:
            return jsonify({'success': True})
        else:
            # Check if the product exists
            global mongodb_available, products_collection
            if mongodb_available and products_collection is not None:
                from bson.objectid import ObjectId
                if ObjectId.is_valid(product_id):
                    # Try to find the product to see if it exists
                    try:
                        existing_product = products_collection.find_one({'_id': ObjectId(product_id)})
                        if existing_product:
                            # Even if no changes were made, we should still return success
                            # This can happen when the same data is submitted again
                            return jsonify({'success': True})
                        else:
                            return jsonify({'error': 'Product not found'}), 404
                    except:
                        return jsonify({'error': 'Product not found'}), 404
                else:
                    return jsonify({'error': 'Invalid product ID'}), 400
            else:
                return jsonify({'error': 'Product not found'}), 404
    except Exception as e:
        print(f"Error updating product: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': 'Failed to update product'}), 500

@app.route('/admin/delete_product/<product_id>', methods=['DELETE'])
def delete_product_route(product_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    # Check if user is admin
    if session.get('user_role') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    try:
        if delete_product(product_id):
            return jsonify({'success': True})
        else:
            return jsonify({'error': 'Product not found'}), 404
    except Exception as e:
        print(f"Error deleting product: {e}")
        return jsonify({'error': 'Failed to delete product'}), 500

@app.route('/admin/orders')
def admin_orders():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Check if user is admin
    if session.get('user_role') != 'admin':
        return redirect(url_for('home'))
    
    try:
        # Get all orders from MongoDB
        from bson.objectid import ObjectId
        from datetime import datetime
        
        all_orders = list(orders_collection.find().sort('created_at', -1))
        
        # Convert ObjectId to string for JSON serialization
        for order in all_orders:
            order['_id'] = str(order['_id'])
            # Format datetime for display
            if 'created_at' in order:
                order['created_at_str'] = order['created_at'].strftime('%Y-%m-%d %H:%M:%S')
        
        return render_template('admin_orders.html', orders=all_orders)
    except Exception as e:
        print(f"Error fetching orders: {e}")
        return render_template('admin_orders.html', error="Failed to load orders")

@app.route('/admin/reports')
def admin_reports():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Check if user is admin
    if session.get('user_role') != 'admin':
        return redirect(url_for('home'))
    
    try:
        # Get all orders from MongoDB for analytics
        from bson.objectid import ObjectId
        from datetime import datetime
        import json
        
        # Fetch all orders
        all_orders = list(orders_collection.find().sort('created_at', -1))
        
        # Calculate sales analytics
        total_sales = 0
        total_orders = len(all_orders)
        product_sales = {}
        daily_sales = {}
        
        for order in all_orders:
            # Total sales
            total_sales += order.get('total_price', 0)
            
            # Product sales count
            items = order.get('items', [])
            for item in items:
                product_name = item.get('name', 'Unknown Product')
                product_sales[product_name] = product_sales.get(product_name, 0) + item.get('quantity', 0)
            
            # Daily sales
            created_at = order.get('created_at')
            if created_at:
                if isinstance(created_at, datetime):
                    date_str = created_at.strftime('%Y-%m-%d')
                    daily_sales[date_str] = daily_sales.get(date_str, 0) + order.get('total_price', 0)
        
        # Get top 5 selling products
        top_products = sorted(product_sales.items(), key=lambda x: x[1], reverse=True)[:5]
        
        # Format data for charts
        top_product_names = [item[0] for item in top_products]
        top_product_quantities = [item[1] for item in top_products]
        
        # Format daily sales for chart
        daily_sales_dates = list(daily_sales.keys())[-30:]  # Last 30 days
        daily_sales_amounts = [daily_sales[date] for date in daily_sales_dates]
        
        # Order status distribution
        status_counts = {'pending': 0, 'confirmed': 0, 'shipped': 0, 'delivered': 0}
        for order in all_orders:
            status = order.get('status', 'pending')
            if status in status_counts:
                status_counts[status] += 1
        
        return render_template('admin_reports.html', 
                             total_sales=total_sales,
                             total_orders=total_orders,
                             top_product_names=json.dumps(top_product_names),
                             top_product_quantities=top_product_quantities,
                             daily_sales_dates=json.dumps(daily_sales_dates),
                             daily_sales_amounts=daily_sales_amounts,
                             status_counts=json.dumps(list(status_counts.values())),
                             status_labels=json.dumps(list(status_counts.keys())))
    except BaseException as error:
        print(f"Error generating reports: {error}")
        return render_template('admin_reports.html', error="Failed to load reports")

@app.route('/admin/order/<order_id>')
def admin_order_detail(order_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Check if user is admin
    if session.get('user_role') != 'admin':
        return redirect(url_for('home'))
    
    try:
        from bson.objectid import ObjectId
        from datetime import datetime, timedelta
        
        print(f"Attempting to fetch order with ID: {order_id}")
        
        # Validate order ID
        if not ObjectId.is_valid(order_id):
            print(f"Invalid order ID format: {order_id}")
            return render_template('admin_order_detail.html', error=f"Invalid order ID format: {order_id}")
        
        # Get order details from MongoDB
        order = orders_collection.find_one({'_id': ObjectId(order_id)})
        
        if not order:
            print(f"Order not found with ID: {order_id}")
            return render_template('admin_order_detail.html', error=f"Order not found with ID: {order_id}")
        
        print(f"Found order: {order}")
        
        # Get user information
        user = None
        if 'user_id' in order and order['user_id']:
            print(f"Looking for user with ID: {order['user_id']} (type: {type(order['user_id'])})")
            # Check if user_id is a string or ObjectId
            if isinstance(order['user_id'], str) and ObjectId.is_valid(order['user_id']):
                if users_collection is not None:
                    try:
                        user = users_collection.find_one({'_id': ObjectId(order['user_id'])})
                        print(f"Found user: {user}")
                    except Exception as e:
                        print(f"Error finding user by string ID: {e}")
            elif isinstance(order['user_id'], ObjectId):
                if users_collection is not None:
                    try:
                        user = users_collection.find_one({'_id': order['user_id']})
                        print(f"Found user: {user}")
                    except Exception as e:
                        print(f"Error finding user by ObjectId: {e}")
            else:
                print(f"User ID format not recognized: {order['user_id']} (type: {type(order['user_id'])})")
        else:
            print("No user_id found in order or user_id is falsy")
        
        # Convert ObjectId to string for JSON serialization
        order['_id'] = str(order['_id'])
        if user:
            user['_id'] = str(user['_id'])
            # Handle datetime serialization for user data
            if 'created_at' in user and user['created_at']:
                if isinstance(user['created_at'], datetime):
                    user['created_at_str'] = user['created_at'].strftime('%Y-%m-%d')
                else:
                    user['created_at_str'] = str(user['created_at'])
            print(f"Final user data being passed to template: {user}")
        
        # Format datetime for display with error handling
        try:
            if 'created_at' in order and order['created_at']:
                if isinstance(order['created_at'], datetime):
                    order['created_at_str'] = order['created_at'].strftime('%Y-%m-%d %H:%M:%S')
                else:
                    # If it's not a datetime object, convert it
                    order['created_at_str'] = str(order['created_at'])
            if 'updated_at' in order and order['updated_at']:
                if isinstance(order['updated_at'], datetime):
                    order['updated_at_str'] = order['updated_at'].strftime('%Y-%m-%d %H:%M:%S')
                else:
                    # If it's not a datetime object, convert it
                    order['updated_at_str'] = str(order['updated_at'])
        except Exception as e:
            print(f"Error formatting datetime: {e}")
            # Set default values if datetime formatting fails
            order['created_at_str'] = "Unknown"
            order['updated_at_str'] = "Unknown"
        
        # Ensure order has required fields
        if 'total_price' not in order:
            order['total_price'] = 0.0
            
        # Rename 'items' to 'order_items' to avoid conflict with dict.items() method
        if 'items' in order:
            order['order_items'] = order.pop('items')
        elif 'order_items' not in order:
            order['order_items'] = []
            
        # Add delivery time estimation based on order status
        if 'created_at' in order and order['created_at']:
            try:
                # Estimated delivery times based on status
                if order.get('status') == 'delivered' and 'updated_at' in order and order['updated_at']:
                    # Actual delivery time
                    delivery_time = order['updated_at'] - order['created_at']
                    order['delivery_time_days'] = delivery_time.days
                    order['delivery_time_hours'] = delivery_time.seconds // 3600
                else:
                    # Estimated delivery time
                    base_delivery_days = 5  # Base delivery time in days
                    if order.get('status') == 'shipped':
                        base_delivery_days = 2  # 2 days if already shipped
                    elif order.get('status') == 'confirmed':
                        base_delivery_days = 3  # 3 days if confirmed
                    elif order.get('status') == 'pending':
                        base_delivery_days = 5  # 5 days if pending
                    
                    # Calculate estimated delivery date
                    if isinstance(order['created_at'], datetime):
                        estimated_delivery = order['created_at'] + timedelta(days=base_delivery_days)
                        order['estimated_delivery_str'] = estimated_delivery.strftime('%Y-%m-%d %H:%M:%S')
                        order['estimated_delivery_days'] = base_delivery_days
            except Exception as e:
                print(f"Error calculating delivery time: {e}")
        
        print(f"Rendering order detail page with order: {order}")
        return render_template('admin_order_detail.html', order=order, user=user)
    except Exception as e:
        print(f"Error fetching order detail: {e}")
        import traceback
        traceback.print_exc()
        return render_template('admin_order_detail.html', error=f"Failed to load order details: {str(e)}")


@app.route('/api/recycle/request', methods=['POST'])
def recycle_request():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['bottle_type', 'quantity', 'pickup_date', 'pickup_address']
        for field in required_fields:
            if field not in data or not data[field]:
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        # Prepare recycle request data
        from datetime import datetime
        recycle_data = {
            'user_id': session['user_id'],
            'bottle_type': data['bottle_type'],
            'quantity': int(data['quantity']),
            'pickup_date': data['pickup_date'],
            'pickup_address': data['pickup_address'],
            'status': 'pending',  # pending, processed, completed, cancelled
            'created_at': datetime.now(),
            'updated_at': datetime.now()
        }
        
        # Add optional fields if provided
        if 'name' in data and data['name']:
            recycle_data['name'] = data['name']
        if 'email' in data and data['email']:
            recycle_data['email'] = data['email']
        if 'phone' in data and data['phone']:
            recycle_data['phone'] = data['phone']
        if 'message' in data and data['message']:
            recycle_data['message'] = data['message']
        
        # Insert recycle request into database
        result = recycle_collection.insert_one(recycle_data)
        return jsonify({
            'success': True,
            'message': 'Recycle request submitted successfully',
            'request_id': str(result.inserted_id)
        })
    except Exception as e:
        print(f"Error processing recycle request: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': 'Failed to process request'}), 500

@app.route('/orders')
def order_history():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Redirect admin users to admin panel
    if session.get('user_role') == 'admin':
        return redirect(url_for('admin'))
    
    # Get user's orders from MongoDB
    try:
        from bson.objectid import ObjectId
        from datetime import datetime
        
        user_orders = list(orders_collection.find({'user_id': session['user_id']}).sort('created_at', -1))
        
        # Convert ObjectId to string for JSON serialization
        for order in user_orders:
            order['_id'] = str(order['_id'])
            # Format datetime for display
            if 'created_at' in order:
                order['created_at_str'] = order['created_at'].strftime('%Y-%m-%d %H:%M:%S')
        
        return render_template('order_history.html', orders=user_orders)
    except Exception as e:
        print(f"Error fetching user orders: {e}")
        return render_template('order_history.html', error="Failed to load orders")

@app.route('/checkout')
def checkout():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Redirect admin users to admin panel
    if session.get('user_role') == 'admin':
        return redirect(url_for('admin'))
    
    return render_template('checkout.html')

@app.route('/order/<order_id>')
def order_detail(order_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Redirect admin users to admin panel
    if session.get('user_role') == 'admin':
        return redirect(url_for('admin'))
    
    return render_template('order_detail.html')

@app.route('/api/orders')
def api_user_orders():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    # Check if user is admin
    if session.get('user_role') == 'admin':
        return jsonify({'error': 'Admins cannot access this API'}), 403
    
    try:
        # Get user's orders from MongoDB
        from bson.objectid import ObjectId
        from datetime import datetime
        
        user_orders = list(orders_collection.find({'user_id': session['user_id']}).sort('created_at', -1))
        
        # Convert ObjectId to string for JSON serialization
        for order in user_orders:
            order['_id'] = str(order['_id'])
            # Format datetime for display
            if 'created_at' in order:
                order['created_at_str'] = order['created_at'].strftime('%Y-%m-%d %H:%M:%S')
        
        return jsonify({
            'success': True,
            'orders': user_orders
        })
    except Exception as e:
        print(f"Error fetching user orders: {e}")
        return jsonify({'error': 'Failed to load orders'}), 500

@app.route('/api/checkout', methods=['POST'])
def api_checkout():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    # Check if user is admin
    if session.get('user_role') == 'admin':
        return jsonify({'error': 'Admins cannot access this API'}), 403
    
    try:
        data = request.get_json()
        
        # Validate required fields
        if 'shipping_info' not in data or 'payment_info' not in data:
            return jsonify({'error': 'Missing required information'}), 400
        
        shipping_info = data['shipping_info']
        payment_info = data['payment_info']
        
        # Get user's cart
        cart_result = get_cart_summary_mongodb(session['user_id'])
        
        if not cart_result['success'] or not cart_result['cart_items']:
            return jsonify({'error': 'Cart is empty'}), 400
        
        # Create order
        from bson.objectid import ObjectId
        from datetime import datetime
        
        order_data = {
            'user_id': session['user_id'],
            'items': cart_result['cart_items'],
            'total_price': cart_result['total_price'],
            'total_items': cart_result['total_items'],
            'shipping_info': shipping_info,
            'payment_info': payment_info,
            'status': 'pending',
            'created_at': datetime.now(),
            'updated_at': datetime.now()
        }
        
        # Insert order into database
        result = orders_collection.insert_one(order_data)
        order_id = str(result.inserted_id)
        
        # Clear user's cart
        clear_cart_mongodb(session['user_id'])
        
        return jsonify({
            'success': True,
            'message': 'Order placed successfully',
            'order_id': order_id
        })
    except Exception as e:
        print(f"Error processing checkout: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': 'Failed to process order'}), 500

@app.route('/api/order/<order_id>')
def api_user_order_detail(order_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    # Check if user is admin
    if session.get('user_role') == 'admin':
        return jsonify({'error': 'Admins cannot access this API'}), 403
    
    try:
        from bson.objectid import ObjectId
        from datetime import datetime, timedelta
        
        print(f"Attempting to fetch order with ID: {order_id}")
        
        # Validate order ID
        if not ObjectId.is_valid(order_id):
            print(f"Invalid order ID format: {order_id}")
            return jsonify({'success': False, 'error': f"Invalid order ID format: {order_id}"}), 400
        
        # Get order details from MongoDB
        order = orders_collection.find_one({'_id': ObjectId(order_id), 'user_id': session['user_id']})
        
        if not order:
            print(f"Order not found with ID: {order_id}")
            return jsonify({'success': False, 'error': f"Order not found with ID: {order_id}"}), 404
        
        print(f"Found order: {order}")
        
        # Convert ObjectId to string for JSON serialization
        order['_id'] = str(order['_id'])
        
        # Format datetime for display with error handling
        try:
            if 'created_at' in order and order['created_at']:
                if isinstance(order['created_at'], datetime):
                    order['created_at_str'] = order['created_at'].strftime('%Y-%m-%d %H:%M:%S')
                else:
                    # If it's not a datetime object, convert it
                    order['created_at_str'] = str(order['created_at'])
            if 'updated_at' in order and order['updated_at']:
                if isinstance(order['updated_at'], datetime):
                    order['updated_at_str'] = order['updated_at'].strftime('%Y-%m-%d %H:%M:%S')
                else:
                    # If it's not a datetime object, convert it
                    order['updated_at_str'] = str(order['updated_at'])
        except Exception as e:
            print(f"Error formatting datetime: {e}")
            # Set default values if datetime formatting fails
            order['created_at_str'] = "Unknown"
            order['updated_at_str'] = "Unknown"
        
        # Ensure order has required fields
        if 'total_price' not in order:
            order['total_price'] = 0.0
            
        # Rename 'items' to 'order_items' to avoid conflict with dict.items() method
        if 'items' in order:
            order['order_items'] = order.pop('items')
        elif 'order_items' not in order:
            order['order_items'] = []
            
        # Add delivery time estimation based on order status
        if 'created_at' in order and order['created_at']:
            try:
                # Estimated delivery times based on status
                if order.get('status') == 'delivered' and 'updated_at' in order and order['updated_at']:
                    # Actual delivery time
                    delivery_time = order['updated_at'] - order['created_at']
                    order['delivery_time_days'] = delivery_time.days
                    order['delivery_time_hours'] = delivery_time.seconds // 3600
                else:
                    # Estimated delivery time
                    base_delivery_days = 5  # Base delivery time in days
                    if order.get('status') == 'shipped':
                        base_delivery_days = 2  # 2 days if already shipped
                    elif order.get('status') == 'confirmed':
                        base_delivery_days = 3  # 3 days if confirmed
                    elif order.get('status') == 'pending':
                        base_delivery_days = 5  # 5 days if pending
                    
                    # Calculate estimated delivery date
                    if isinstance(order['created_at'], datetime):
                        estimated_delivery = order['created_at'] + timedelta(days=base_delivery_days)
                        order['estimated_delivery_str'] = estimated_delivery.strftime('%Y-%m-%d %H:%M:%S')
                        order['estimated_delivery_days'] = base_delivery_days
            except Exception as e:
                print(f"Error calculating delivery time: {e}")
        
        print(f"Returning order detail: {order}")
        return jsonify({
            'success': True,
            'order': order
        })
    except Exception as e:
        print(f"Error fetching order detail: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': f"Failed to load order details: {str(e)}"}), 500

@app.route('/api/admin/order/<order_id>/status', methods=['PUT'])
def update_order_status(order_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    # Check if user is admin
    if session.get('user_role') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    try:
        data = request.get_json()
        new_status = data.get('status')
        
        if not new_status:
            return jsonify({'error': 'Status is required'}), 400
        
        # Validate status
        valid_statuses = ['pending', 'confirmed', 'shipped', 'delivered']
        if new_status not in valid_statuses:
            return jsonify({'error': 'Invalid status'}), 400
        
        # Update order status in MongoDB
        from bson.objectid import ObjectId
        from datetime import datetime
        
        result = orders_collection.update_one(
            {'_id': ObjectId(order_id)},
            {
                '$set': {
                    'status': new_status,
                    'updated_at': datetime.now()
                }
            }
        )
        
        if result.modified_count > 0:
            return jsonify({
                'success': True,
                'message': 'Status updated successfully'
            })
        else:
            return jsonify({'error': 'Order not found or no changes made'}), 404
    except Exception as e:
        print(f"Error updating order status: {e}")
        return jsonify({'error': 'Failed to update status'}), 500

@app.route('/admin/login_history')
def admin_login_history():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Check if user is admin
    if session.get('user_role') != 'admin':
        return redirect(url_for('home'))
    
    try:
        # Get all users from MongoDB users collection
        global mongodb_available, users_collection
        if mongodb_available and users_collection is not None:
            from bson.objectid import ObjectId
            from datetime import datetime
            
            # Fetch all users
            users = list(users_collection.find())
            
            # Convert ObjectId to string for JSON serialization
            user_list = []
            for user in users:
                user_data = {
                    '_id': str(user['_id']),
                    'name': user.get('name', 'Unknown'),
                    'email': user.get('email', 'Unknown'),
                    'role': user.get('role', 'user'),
                    'last_login': user.get('last_login', None),
                    'created_at': user.get('created_at', None)
                }
                
                # Format datetime for display if available
                if user_data['last_login'] and isinstance(user_data['last_login'], datetime):
                    user_data['last_login_str'] = user_data['last_login'].strftime('%Y-%m-%d %H:%M:%S')
                elif user_data['last_login']:
                    user_data['last_login_str'] = str(user_data['last_login'])
                else:
                    user_data['last_login_str'] = 'Never'
                    
                if user_data['created_at'] and isinstance(user_data['created_at'], datetime):
                    user_data['created_at_str'] = user_data['created_at'].strftime('%Y-%m-%d %H:%M:%S')
                elif user_data['created_at']:
                    user_data['created_at_str'] = str(user_data['created_at'])
                else:
                    user_data['created_at_str'] = 'Unknown'
                
                user_list.append(user_data)
            
            # Sort by last login time (newest first), with None values at the end
            user_list.sort(key=lambda x: x.get('last_login_str', ''), reverse=True)
            
            return render_template('admin_login_history.html', users=user_list)
        else:
            return render_template('admin_login_history.html', users=[], error="Database not available")
    except Exception as e:
        print(f"Error fetching user data: {e}")
        return render_template('admin_login_history.html', users=[], error="Failed to load user data")

@app.route('/admin/users')
def admin_users():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Check if user is admin
    if session.get('user_role') != 'admin':
        return redirect(url_for('home'))
    
    try:
        # Get all users from MongoDB users collection
        global mongodb_available, users_collection
        if mongodb_available and users_collection is not None:
            from bson.objectid import ObjectId
            from datetime import datetime
            
            # Fetch all users
            users = list(users_collection.find())
            
            # Convert ObjectId to string for JSON serialization
            user_list = []
            for user in users:
                user_data = {
                    '_id': str(user['_id']),
                    'name': user.get('name', 'Unknown'),
                    'email': user.get('email', 'Unknown'),
                    'role': user.get('role', 'user'),
                    'last_login': user.get('last_login', None),
                    'created_at': user.get('created_at', None)
                }
                
                # Format datetime for display if available
                if user_data['last_login'] and isinstance(user_data['last_login'], datetime):
                    user_data['last_login_str'] = user_data['last_login'].strftime('%Y-%m-%d %H:%M:%S')
                elif user_data['last_login']:
                    user_data['last_login_str'] = str(user_data['last_login'])
                else:
                    user_data['last_login_str'] = 'Never'
                    
                if user_data['created_at'] and isinstance(user_data['created_at'], datetime):
                    user_data['created_at_str'] = user_data['created_at'].strftime('%Y-%m-%d %H:%M:%S')
                elif user_data['created_at']:
                    user_data['created_at_str'] = str(user_data['created_at'])
                else:
                    user_data['created_at_str'] = 'Unknown'
                
                user_list.append(user_data)
            
            # Sort by last login time (newest first), with None values at the end
            user_list.sort(key=lambda x: x.get('last_login_str', ''), reverse=True)
            
            return render_template('admin_users.html', users=user_list)
        else:
            return render_template('admin_users.html', users=[], error="Database not available")
    except Exception as e:
        print(f"Error fetching user data: {e}")
        return render_template('admin_users.html', users=[], error="Failed to load user data")

@app.route('/admin/recycle_requests')
def admin_recycle_requests():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Check if user is admin
    if session.get('user_role') != 'admin':
        return redirect(url_for('home'))
    
    try:
        # Get all recycle requests from MongoDB
        global mongodb_available, recycle_collection
        if mongodb_available and recycle_collection is not None:
            from bson.objectid import ObjectId
            
            # Fetch all recycle requests, sorted by creation date
            recycle_requests = list(recycle_collection.find().sort('created_at', -1))
            
            # Convert ObjectId to string for JSON serialization
            for request in recycle_requests:
                request['_id'] = str(request['_id'])
                # Format datetime for display
                if 'created_at' in request:
                    request['created_at_str'] = request['created_at'].strftime('%Y-%m-%d %H:%M:%S')
                if 'updated_at' in request:
                    request['updated_at_str'] = request['updated_at'].strftime('%Y-%m-%d %H:%M:%S')
            
            return render_template('admin_recycle.html', recycle_requests=recycle_requests)
        else:
            return render_template('admin_recycle.html', recycle_requests=[], error="Database not available")
            
    except Exception as e:
        print(f"Error fetching recycle requests: {e}")
        return render_template('admin_recycle.html', recycle_requests=[], error="Failed to load recycle requests")

@app.route('/api/admin/recycle_requests')
def api_admin_recycle_requests():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    # Check if user is admin
    if session.get('user_role') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    try:
        # Get all recycle requests from MongoDB
        global mongodb_available, recycle_collection
        if mongodb_available and recycle_collection is not None:
            from bson.objectid import ObjectId
            from datetime import datetime
            
            # Fetch all recycle requests, sorted by creation date
            recycle_requests = list(recycle_collection.find().sort('created_at', -1))
            
            # Convert ObjectId to string for JSON serialization
            for request in recycle_requests:
                request['_id'] = str(request['_id'])
                # Format datetime for display
                if 'created_at' in request:
                    request['created_at_str'] = request['created_at'].strftime('%Y-%m-%d %H:%M:%S')
                if 'updated_at' in request:
                    request['updated_at_str'] = request['updated_at'].strftime('%Y-%m-%d %H:%M:%S')
            
            return jsonify({
                'success': True,
                'recycle_requests': recycle_requests
            })
        else:
            return jsonify({'error': 'Database not available'}), 500
            
    except Exception as e:
        print(f"Error fetching recycle requests: {e}")
        return jsonify({'error': 'Failed to load recycle requests'}), 500

@app.route('/api/admin/recycle_request/<request_id>/status', methods=['PUT'])
def update_recycle_request_status(request_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    # Check if user is admin
    if session.get('user_role') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    try:
        data = request.get_json()
        new_status = data.get('status')
        
        if not new_status:
            return jsonify({'error': 'Status is required'}), 400
        
        # Validate status
        valid_statuses = ['pending', 'processed', 'completed', 'cancelled']
        if new_status not in valid_statuses:
            return jsonify({'error': 'Invalid status'}), 400
        
        # Update recycle request status in MongoDB
        global mongodb_available, recycle_collection
        if mongodb_available and recycle_collection is not None:
            from bson.objectid import ObjectId
            from datetime import datetime
            
            result = recycle_collection.update_one(
                {'_id': ObjectId(request_id)},
                {
                    '$set': {
                        'status': new_status,
                        'updated_at': datetime.now()
                    }
                }
            )
            
            if result.modified_count > 0:
                return jsonify({
                    'success': True,
                    'message': 'Status updated successfully'
                })
            else:
                return jsonify({'error': 'Request not found or no changes made'}), 404
        else:
            return jsonify({'error': 'Database not available'}), 500
            
    except Exception as e:
        print(f"Error updating recycle request status: {e}")
        return jsonify({'error': 'Failed to update status'}), 500

# User Management API Routes
@app.route('/api/admin/user/<user_id>/role', methods=['PUT'])
def update_user_role(user_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    # Check if user is admin
    if session.get('user_role') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    try:
        data = request.get_json()
        new_role = data.get('role')
        
        if not new_role:
            return jsonify({'error': 'Role is required'}), 400
        
        # Validate role
        valid_roles = ['user', 'admin']
        if new_role not in valid_roles:
            return jsonify({'error': 'Invalid role'}), 400
        
        # Update user role in MongoDB
        global mongodb_available, users_collection
        if mongodb_available and users_collection is not None:
            from bson.objectid import ObjectId
            
            # Prevent removing admin role from the current user
            if session.get('user_id') == user_id and new_role != 'admin':
                return jsonify({'error': 'Cannot remove admin role from yourself'}), 400
            
            result = users_collection.update_one(
                {'_id': ObjectId(user_id)},
                {
                    '$set': {
                        'role': new_role
                    }
                }
            )
            
            if result.modified_count > 0:
                return jsonify({
                    'success': True,
                    'message': 'Role updated successfully'
                })
            else:
                return jsonify({'error': 'User not found or no changes made'}), 404
        else:
            return jsonify({'error': 'Database not available'}), 500
            
    except Exception as e:
        print(f"Error updating user role: {e}")
        return jsonify({'error': 'Failed to update role'}), 500

@app.route('/api/admin/user/<user_id>', methods=['DELETE'])
def delete_user(user_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    # Check if user is admin
    if session.get('user_role') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    try:
        # Prevent deleting the current user
        if session.get('user_id') == user_id:
            return jsonify({'error': 'Cannot delete yourself'}), 400
        
        # Delete user from MongoDB
        global mongodb_available, users_collection
        if mongodb_available and users_collection is not None:
            from bson.objectid import ObjectId
            
            # Check if user exists and is not an admin
            user = users_collection.find_one({'_id': ObjectId(user_id)})
            if not user:
                return jsonify({'error': 'User not found'}), 404
            
            # Prevent deleting other admin users
            if user.get('role') == 'admin':
                return jsonify({'error': 'Cannot delete admin users'}), 400
            
            result = users_collection.delete_one({'_id': ObjectId(user_id)})
            
            if result.deleted_count > 0:
                return jsonify({
                    'success': True,
                    'message': 'User deleted successfully'
                })
            else:
                return jsonify({'error': 'User not found'}), 404
        else:
            return jsonify({'error': 'Database not available'}), 500
            
    except Exception as e:
        print(f"Error deleting user: {e}")
        return jsonify({'error': 'Failed to delete user'}), 500

if __name__ == '__main__':
    create_sample_data()
    app.run(debug=True, host='0.0.0.0', port=5000)

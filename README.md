# Water Bottle Store

A full-featured e-commerce web application for selling water bottles with user authentication, product management, and email notifications.

## Features

- User authentication (login/signup)
- Welcome email for new users
- Product catalog with 50+ water bottle varieties
- Product details with images and features
- CRUD operations for product management
- User profile section
- Responsive design with Bootstrap
- RESTful API for product data

## Technologies Used

- **Frontend**: HTML, CSS, JavaScript, Bootstrap 5
- **Backend**: Python Flask
- **Database**: MongoDB
- **Email**: Flask-Mail

## Setup Instructions

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Environment Variables**:
   Update the [.env](file:///C:/Users/EJAX%20AHMED/Desktop/WASP/.env) file with your:
   - MongoDB connection string
   - Email credentials (for Gmail, use App Passwords)

3. **Start MongoDB**:
   Make sure MongoDB is running on your system.

4. **Run the Application**:
   ```bash
   python app.py
   ```

5. **Access the Application**:
   Open your browser and go to `http://localhost:5000`

## Database Collections

The application uses two collections:
1. `users` - Stores user information
2. `products` - Stores water bottle product information

Sample data will be automatically created on first run.

## Admin Functionality

To access the admin panel, you'll need to manually set a user as admin in the database or modify the admin route in [app.py](file:///C:/Users/EJAX%20AHMED/Desktop/WASP/app.py).

## API Endpoints

- `GET /api/products` - Get all products
- `GET /api/product/<id>` - Get a specific product
- `POST /admin/add_product` - Add a new product
- `PUT /admin/update_product/<id>` - Update a product
- `DELETE /admin/delete_product/<id>` - Delete a product

## Directory Structure

```
water-bottle-store/
├── app.py              # Main application file
├── requirements.txt    # Python dependencies
├── .env               # Environment variables
├── templates/         # HTML templates
│   ├── base.html
│   ├── login.html
│   ├── signup.html
│   ├── home.html
│   ├── product_detail.html
│   ├── profile.html
│   └── admin.html
└── static/            # Static assets
    ├── css/
    │   └── styles.css
    └── js/
        └── scripts.js
```
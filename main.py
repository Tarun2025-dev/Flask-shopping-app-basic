from flask import Flask, render_template, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv
import os
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_dance.contrib.google import make_google_blueprint, google
import requests 
import google.generativeai as genai

genai.configure(api_key=os.environ.get("YOUR_GEMINI_KEY"))
#print(genai.list_models())
for model in genai.list_models():
    print(model.name)

os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'# to enable http and not https
app = Flask(__name__)
app.secret_key = "super-secret-key-123"
# app.secret_key = os.getenv("SECRET_KEY")
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///ecom.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    image = db.Column(db.String(200))

class Products(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    price = db.Column(db.Integer)
    image = db.Column(db.String(200))
    description = db.Column(db.String(300))
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'))
    category = db.relationship('Category', backref=db.backref('products', lazy=True))

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    address = db.Column(db.Text, nullable=True)

class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    address = db.Column(db.Text, nullable=True)


# Delete the database file
#if os.path.exists('./instance/ecom.db'):  
#    os.remove('./instance/ecom.db')
#    print("Database deleted!")


# Create tables
with app.app_context():
    db.create_all()

# Register OAuth blueprint
google_bp = make_google_blueprint(
    client_id=os.environ.get("YOUR_CLIENT_ID"),
    client_secret=os.environ.get("YOUR-CLIENT_SECRET"),
     scope=["openid", "https://www.googleapis.com/auth/userinfo.email", "https://www.googleapis.com/auth/userinfo.profile"],
    redirect_to="oauth_callback"
)
app.register_blueprint(google_bp, url_prefix="/login")

@app.route('/chat', methods=['POST'])
def chat():
    user_message = request.json.get('message')
    model = genai.GenerativeModel('gemini-2.5-flash') #This one works!
    response = model.generate_content(user_message)
    return {"reply": response.text}
    
# OAuth callback
@app.route('/oauth_callback')
def oauth_callback():
    if google.authorized:
        resp = google.get("/oauth2/v2/userinfo")
        user_info = resp.json()
        
        email = user_info.get("email")
        name = user_info.get("name")
        
        if not email:
            return "Could not get email from Google", 400
        
        # Create user if doesn't exist
        user = User.query.filter_by(email=email).first()
        if not user:
            user = User(
                username=email.split('@')[0],  # Use email prefix as username
                password="oauth", 
                email=email,
                phone="",
                address=""
            )
            db.session.add(user)
            db.session.commit()
        
        session['user'] = user.username
        return redirect(url_for('home'))
        

# REGISTER - Hash the password before saving
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('user')
        password = request.form.get('password')
        email = request.form.get('email')
        phone = request.form.get('phone')
        address = request.form.get('address')        
        # Check if username or email already exists
        if User.query.filter_by(username=username).first():
            return "Username already exists!"
        if User.query.filter_by(email=email).first():
            return "Email already exists!"
        
        # Hash the password
        hashed_password = generate_password_hash(password)
        
        # Save all data to database
        new_user = User(
            username=username, 
            password=hashed_password,
            email=email,
            phone=phone,
            address=address
        )
        db.session.add(new_user)
        db.session.commit()
        
        session['user'] = username
        return redirect(url_for('home'))
    
    return render_template('register.html')

# LOGIN - Check hashed password
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('user')
        password = request.form.get('password')
        
        # Find user in database
        user = User.query.filter_by(username=username).first()
        
        # Check if user exists and password matches
        if user and check_password_hash(user.password, password):
            session['user'] = username
            return redirect(url_for('home'))
        else:
            return "Invalid username or password"
    
    return render_template('login.html')

@app.route('/registeradmin', methods=['GET', 'POST'])
def registeradmin():
    if request.method == 'POST':
        username = request.form.get('user')
        password = request.form.get('password')
        email = request.form.get('email')
        phone = request.form.get('phone')
        address = request.form.get('address')        
        # Check if username or email already exists
        if Admin.query.filter_by(username=username).first():
            return "Username already exists!"
        if Admin.query.filter_by(email=email).first():
            return "Email already exists!"
        
        # Hash the password
        hashed_password = generate_password_hash(password)
        
        # Save all data to database
        new_user = Admin(
            username=username, 
            password=hashed_password,
            email=email,
            phone=phone,
            address=address
        )
        db.session.add(new_user)
        db.session.commit()
        
        session['user'] = username
        return redirect(url_for('home'))
    
    return render_template('registeradmin.html')

# LOGIN - Check hashed password
@app.route('/loginadmin', methods=['GET', 'POST'])
def loginadmin():
    if request.method == 'POST':
        username = request.form.get('user')
        password = request.form.get('password')
        
        # Find user in database
        user = Admin.query.filter_by(username=username).first()
        
        # Check if user exists and password matches
        if user and check_password_hash(user.password, password):
            session['user'] = username
            return redirect(url_for('home'))
        else:
            return "Invalid username or password"
    
    return render_template('loginadmin.html')






@app.route('/')
def home():    
    categories = Category.query.all()
    return render_template("index.html", categories=categories)

@app.route('/category/<int:category_id>')
def category_view(category_id):
    category = Category.query.get_or_404(category_id)
    products = Products.query.filter_by(category_id=category.id).all()
    if 'user' not in session:
        return redirect(url_for('login'))
    else:    
        return render_template("category.html", category=category, products=products)

@app.route('/profile')
def view_profile():
    if 'user' not in session:
        redirect(url_for('login'))
    user=session['user']    
    return render_template("user-profile.html",user=user)

@app.route('/add_to_cart/<int:product_id>', methods=['POST'])
def add_to_cart(product_id):
    product = Products.query.get_or_404(product_id)

    cart = session.get('cart', {})
    if str(product_id) in cart:
        cart[str(product_id)] += 1
    else:
        cart[str(product_id)] = 1

    session['cart'] = cart
    return redirect(url_for('view_cart'))


@app.route('/remove_from_cart/<int:product_id>')
def remove_from_cart(product_id):
    cart = session.get('cart', {})
    if str(product_id) in cart:
        del cart[str(product_id)]
    session['cart'] = cart
    session.modified = True
    return redirect(url_for('view_cart'))

@app.route('/update_cart/<int:product_id>/<action>')
def update_cart(product_id, action):
    cart = session.get('cart', {})
    if str(product_id) in cart:
        if action == 'increase':
            cart[str(product_id)] += 1
        elif action == 'decrease':
            cart[str(product_id)] = max(1, cart[str(product_id)] - 1)
    session['cart'] = cart
    session.modified = True
    return redirect(url_for('view_cart')) #url_for(function_name)


@app.route('/cart')
def view_cart():
    cart = session.get('cart', {})
    products = []
    total = 0

    for pid, qty in cart.items():
        product = Products.query.get(int(pid))
        subtotal = product.price * qty
        total += subtotal
        products.append({
            'product': product,
            'quantity': qty,
            'subtotal': subtotal
        })

    gst = int(total * 0.18)
    final_total = total + gst

    return render_template("cart.html", products=products, total=total, gst=gst, final_total=final_total)

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('home'))



if __name__ == '__main__':
    app.run(port=5000,debug=True)

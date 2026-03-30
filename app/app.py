from flask import Flask, render_template, jsonify, request, session, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from datetime import datetime
import os
import hashlib
import json

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'divine-glame-secret-2024')
CORS(app)

# Database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get(
    'DATABASE_URL',
    'sqlite:///app.db' if os.environ.get('FLASK_ENV', '').lower() == 'development' else 'postgresql://divine_user:divine_pass@db:5432/divine_glame'
)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ─────────────── MODELS ───────────────

class Category(db.Model):
    __tablename__ = 'categories'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    slug = db.Column(db.String(100), unique=True, nullable=False)
    products = db.relationship('Product', backref='category', lazy=True)

class Product(db.Model):
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Float, nullable=False)
    original_price = db.Column(db.Float)
    image_url = db.Column(db.String(500))
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'))
    sizes = db.Column(db.String(200), default='S,M,L,XL')
    colors = db.Column(db.String(200), default='Noir,Blanc,Beige')
    stock = db.Column(db.Integer, default=50)
    featured = db.Column(db.Boolean, default=False)
    new_arrival = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'price': self.price,
            'original_price': self.original_price,
            'image_url': self.image_url,
            'category': self.category.name if self.category else None,
            'category_slug': self.category.slug if self.category else None,
            'sizes': self.sizes.split(',') if self.sizes else [],
            'colors': self.colors.split(',') if self.colors else [],
            'stock': self.stock,
            'featured': self.featured,
            'new_arrival': self.new_arrival,
            'discount': round((1 - self.price / self.original_price) * 100) if self.original_price and self.original_price > self.price else 0
        }

class Order(db.Model):
    __tablename__ = 'orders'
    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(200), nullable=False)
    customer_email = db.Column(db.String(200), nullable=False)
    customer_phone = db.Column(db.String(50))
    address = db.Column(db.Text)
    items = db.Column(db.Text)  # JSON string
    total = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(50), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Newsletter(db.Model):
    __tablename__ = 'newsletter'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(200), unique=True, nullable=False)
    subscribed_at = db.Column(db.DateTime, default=datetime.utcnow)

# ─────────────── ROUTES WEB ───────────────

@app.route('/')
def index():
    featured = Product.query.filter_by(featured=True).limit(6).all()
    new_arrivals = Product.query.filter_by(new_arrival=True).limit(4).all()
    categories = Category.query.all()
    return render_template('index.html',
                           featured=featured,
                           new_arrivals=new_arrivals,
                           categories=categories)

@app.route('/shop')
def shop():
    category_slug = request.args.get('category', '')
    search = request.args.get('search', '')
    sort = request.args.get('sort', 'newest')
    page = request.args.get('page', 1, type=int)

    query = Product.query
    if category_slug:
        cat = Category.query.filter_by(slug=category_slug).first()
        if cat:
            query = query.filter_by(category_id=cat.id)
    if search:
        query = query.filter(Product.name.ilike(f'%{search}%'))

    if sort == 'price_asc':
        query = query.order_by(Product.price.asc())
    elif sort == 'price_desc':
        query = query.order_by(Product.price.desc())
    else:
        query = query.order_by(Product.created_at.desc())

    products = query.paginate(page=page, per_page=12, error_out=False)
    categories = Category.query.all()
    return render_template('shop.html',
                           products=products,
                           categories=categories,
                           current_category=category_slug,
                           search=search,
                           sort=sort)

@app.route('/product/<int:product_id>')
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    related = Product.query.filter_by(category_id=product.category_id)\
                           .filter(Product.id != product_id).limit(4).all()
    return render_template('product.html', product=product, related=related)

@app.route('/cart')
def cart():
    return render_template('cart.html')

@app.route('/checkout')
def checkout():
    return render_template('checkout.html')

@app.route('/about')
def about():
    return render_template('about.html')

# ─────────────── API REST ───────────────

@app.route('/api/products', methods=['GET'])
def api_products():
    category_slug = request.args.get('category')
    featured = request.args.get('featured')
    limit = request.args.get('limit', 50, type=int)

    query = Product.query
    if category_slug:
        cat = Category.query.filter_by(slug=category_slug).first()
        if cat:
            query = query.filter_by(category_id=cat.id)
    if featured:
        query = query.filter_by(featured=True)

    products = query.limit(limit).all()
    return jsonify([p.to_dict() for p in products])

@app.route('/api/products/<int:product_id>', methods=['GET'])
def api_product(product_id):
    product = Product.query.get_or_404(product_id)
    return jsonify(product.to_dict())

@app.route('/api/categories', methods=['GET'])
def api_categories():
    cats = Category.query.all()
    return jsonify([{'id': c.id, 'name': c.name, 'slug': c.slug} for c in cats])

@app.route('/api/orders', methods=['POST'])
def api_create_order():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400

    order = Order(
        customer_name=data.get('name'),
        customer_email=data.get('email'),
        customer_phone=data.get('phone', ''),
        address=data.get('address', ''),
        items=json.dumps(data.get('items', [])),
        total=data.get('total', 0),
        status='confirmed'
    )
    db.session.add(order)
    db.session.commit()
    return jsonify({'success': True, 'order_id': order.id, 'message': 'Commande confirmée!'}), 201

@app.route('/api/newsletter', methods=['POST'])
def api_newsletter():
    data = request.get_json()
    email = data.get('email', '').strip()
    if not email:
        return jsonify({'error': 'Email requis'}), 400
    existing = Newsletter.query.filter_by(email=email).first()
    if existing:
        return jsonify({'message': 'Déjà inscrit(e)!'}), 200
    sub = Newsletter(email=email)
    db.session.add(sub)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Bienvenue dans la famille Divine Glamé!'}), 201

import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@app.route('/api/health', methods=['GET'])
def health():
    try:
        db.session.execute(db.text('SELECT 1'))
        db_status = 'connected'
    except Exception as e:
        logger.error(f'Database connection error: {str(e)}')
        db_status = 'error'
    return jsonify({
        'status': 'ok',
        'service': 'Divine Glamé Store',
        'database': db_status,
        'timestamp': datetime.utcnow().isoformat()
    })

# ─────────────── SEED DATA ───────────────

def seed_data():
    if os.environ.get('FLASK_ENV', '').lower() != 'development' and Category.query.count() > 0:
        return

    cats = [
        Category(name='Robes', slug='robes'),
        Category(name='Hauts', slug='hauts'),
        Category(name='Pantalons', slug='pantalons'),
        Category(name='Accessoires', slug='accessoires'),
        Category(name='Sacs', slug='sacs'),
    ]
    for c in cats:
        db.session.add(c)
    db.session.commit()

    products_data = [
        # Robes
        dict(name='Robe Évasée Dorée', description='Une robe évasée luxueuse avec des reflets dorés, parfaite pour les soirées élégantes.', price=45000, original_price=65000, image_url='https://images.unsplash.com/photo-1595777457583-95e059d581b8?w=600', category_id=1, sizes='XS,S,M,L', colors='Or,Champagne', featured=True, new_arrival=True, stock=15),
        dict(name='Robe Midi Fleurie', description='Robe midi avec imprimé floral délicat, idéale pour les occasions spéciales.', price=38000, original_price=None, image_url='https://images.unsplash.com/photo-1572804013309-59a88b7e92f1?w=600', category_id=1, sizes='S,M,L,XL', colors='Rose,Blanc,Bleu', featured=True, new_arrival=False, stock=20),
        dict(name='Robe Longue Nuit', description='Robe longue en satin noir, coupe sirène pour une allure sophistiquée.', price=72000, original_price=90000, image_url='https://images.unsplash.com/photo-1566479179817-b8a04e61f80c?w=600', category_id=1, sizes='XS,S,M,L,XL', colors='Noir', featured=True, new_arrival=False, stock=10),
        dict(name='Robe Casual Chic', description='Robe décontractée mais chic, pour un look quotidien raffiné.', price=28000, original_price=None, image_url='https://images.unsplash.com/photo-1515372039744-b8f02a3ae446?w=600', category_id=1, sizes='S,M,L', colors='Beige,Caramel,Blanc', featured=False, new_arrival=True, stock=30),

        # Hauts
        dict(name='Blouse Satin Crème', description='Blouse en satin crème avec col V délicat et manches bouffantes.', price=22000, original_price=None, image_url='https://images.unsplash.com/photo-1582142839970-2b9e04b60f65?w=600', category_id=2, sizes='XS,S,M,L,XL', colors='Crème,Blanc,Rose poudré', featured=True, new_arrival=True, stock=25),
        dict(name='Top Brodé Premium', description='Top avec broderies artisanales, mélange tradition et modernité.', price=18500, original_price=25000, image_url='https://images.unsplash.com/photo-1509631179647-0177331693ae?w=600', category_id=2, sizes='S,M,L', colors='Blanc,Noir,Bordeaux', featured=False, new_arrival=False, stock=18),
        dict(name='Chemise Oversize Luxe', description='Chemise oversize en lin de qualité, style éditorial moderne.', price=32000, original_price=None, image_url='https://images.unsplash.com/photo-1594938298603-c8148c4b4c04?w=600', category_id=2, sizes='S,M,L,XL,XXL', colors='Blanc,Bleu ciel,Vert sauge', featured=False, new_arrival=True, stock=22),

        # Pantalons
        dict(name='Pantalon Tailleur Noir', description='Pantalon tailleur coupe droite, tissu premium anti-froissage.', price=35000, original_price=None, image_url='https://images.unsplash.com/photo-1594938374182-a55e3e9c3dc4?w=600', category_id=3, sizes='34,36,38,40,42,44', colors='Noir,Marine,Gris anthracite', featured=True, new_arrival=False, stock=28),
        dict(name='Jean Slim Femme', description='Jean slim taille haute, coupe flatteuse et confortable.', price=29500, original_price=39000, image_url='https://images.unsplash.com/photo-1541099649105-f69ad21f3246?w=600', category_id=3, sizes='34,36,38,40,42', colors='Indigo,Noir,Gris clair', featured=False, new_arrival=True, stock=35),

        # Accessoires
        dict(name='Ceinture Cuir Dorée', description='Ceinture en cuir véritable avec boucle dorée, détail luxueux.', price=15000, original_price=None, image_url='https://images.unsplash.com/photo-1624378439575-d8705ad7ae80?w=600', category_id=4, sizes='S,M,L', colors='Noir,Marron,Cognac', featured=False, new_arrival=True, stock=40),
        dict(name='Foulard Soie Premium', description='Foulard en soie naturelle avec motifs géométriques exclusifs.', price=12000, original_price=18000, image_url='https://images.unsplash.com/photo-1601924994987-69e26d50dc26?w=600', category_id=4, sizes='Unique', colors='Multicolore,Noir et or,Rouge', featured=True, new_arrival=False, stock=50),

        # Sacs
        dict(name='Sac Tote Cuir', description='Grand sac tote en cuir authentique, spacieux et élégant.', price=55000, original_price=75000, image_url='https://images.unsplash.com/photo-1548036328-c9fa89d128fa?w=600', category_id=5, sizes='Unique', colors='Noir,Marron,Camel', featured=True, new_arrival=False, stock=12),
        dict(name='Pochette Soirée', description='Pochette soirée en satin brodé, accessoire indispensable.', price=25000, original_price=None, image_url='https://images.unsplash.com/photo-1584917865442-de89df76afd3?w=600', category_id=5, sizes='Unique', colors='Or,Argent,Noir', featured=True, new_arrival=True, stock=20),
    ]

    for pd in products_data:
        p = Product(**pd)
        db.session.add(p)
    db.session.commit()


with app.app_context():
    db.create_all()
    seed_data()

@app.errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    logger.error(f'Server error: {str(error)}')
    return 'Internal Server Error', 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)

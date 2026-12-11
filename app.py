import os
from flask import Flask, render_template, request, jsonify, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from groq import Groq
from dotenv import load_dotenv
import datetime

load_dotenv()
app = Flask(__name__)

app.config['SECRET_KEY'] = 'techverse_secret_key_ultra_securisee_2026'
import os
db_url = os.environ.get('DATABASE_URL', 'sqlite:///techverse.db')
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)
app.config['SQLALCHEMY_DATABASE_URI'] = db_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

csrf = CSRFProtect(app)
db = SQLAlchemy(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'accueil'

client = Groq(api_key="COLLE_TA_CLE_GROQ_ICI")

# ==========================================
# 1. BASE DE DONNÉES (Identique)
# ==========================================
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default='user')
    orders = db.relationship('Order', backref='user', lazy=True)
    favorites = db.relationship('Favorite', backref='user', lazy=True)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    prix = db.Column(db.String(20), nullable=False)
    image = db.Column(db.String(255), nullable=False)
    categorie = db.Column(db.String(50), nullable=False)
    ordre = db.Column(db.Integer, default=99) # NOUVEAU : Position du produit

class CartItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    product = db.relationship('Product', backref='cart_items')

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    date_commande = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    total = db.Column(db.Float, nullable=False)
    items = db.relationship('OrderItem', backref='order', lazy=True)

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    product = db.relationship('Product')

class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    commentaire = db.Column(db.Text, nullable=False)
    date = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    user = db.relationship('User', backref='reviews')
    product = db.relationship('Product', backref='reviews')

class Favorite(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ==========================================
# 2. INITIALISATION
# ==========================================
with app.app_context():
    db.create_all()
    if not User.query.filter_by(email="admin@techverse.com").first():
        admin = User(email="admin@techverse.com", role="admin", password_hash=generate_password_hash("admin123", method='pbkdf2:sha256'))
        db.session.add(admin)
        db.session.commit()

    if not Product.query.first():
        produits_defaut = [
            Product(nom="Casque Sans Fil Pro", prix="299", image="https://images.unsplash.com/photo-1505740420928-5e560c06d30e?q=80&w=400&auto=format&fit=crop", categorie="Audio"),
            Product(nom="Montre Connectée X", prix="199", image="https://images.unsplash.com/photo-1523275335684-37898b6baf30?q=80&w=400&auto=format&fit=crop", categorie="Wearables"),
            Product(nom="Enceinte Bluetooth", prix="149", image="https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?q=80&w=400&auto=format&fit=crop", categorie="Audio"),
            Product(nom="Drone Caméra 4K", prix="899", image="https://images.unsplash.com/photo-1473968512647-3e447244af8f?q=80&w=400&auto=format&fit=crop", categorie="Gadgets"),
            Product(nom="Station de Charge 3-en-1", prix="49", image="https://images.unsplash.com/photo-1615526675159-e248c3021d3f?q=80&w=400&auto=format&fit=crop", categorie="Accessories"),
            Product(nom="Gimbal Smartphone", prix="89", image="https://images.unsplash.com/photo-1512790182412-b19e6d62bc39?q=80&w=400&auto=format&fit=crop", categorie="Accessories"),
            Product(nom="Clavier Mécanique RGB", prix="129", image="https://images.unsplash.com/photo-1595225476474-87563907a212?q=80&w=400&auto=format&fit=crop", categorie="Accessories"),
            Product(nom="Souris Gamer Pro", prix="79", image="https://images.unsplash.com/photo-1527814050087-3793815479db?q=80&w=400&auto=format&fit=crop", categorie="Accessories"),
            Product(nom="Écran 4K 27 pouces", prix="499", image="https://images.unsplash.com/photo-1527443224154-c4a3942d3acf?q=80&w=400&auto=format&fit=crop", categorie="Gadgets"),
            Product(nom="Micro Casque Streamer", prix="159", image="https://images.unsplash.com/photo-1590602847861-f357a9332bbc?q=80&w=400&auto=format&fit=crop", categorie="Audio")
        ]
        db.session.add_all(produits_defaut)
        db.session.commit()

# ==========================================
# 3. ROUTES PRINCIPALES (Avec Filtres et Pagination)
# ==========================================
@app.route('/')
def accueil():
    favoris_ids = [f.product_id for f in current_user.favorites] if current_user.is_authenticated else []
    # On trie par 'ordre' croissant. Si deux produits ont le même ordre, on trie par ID.
    produits = Product.query.order_by(Product.ordre.asc(), Product.id.asc()).limit(6).all()
    return render_template('index.html', produits=produits, taille_panier=CartItem.query.count(), vue="home", favoris_ids=favoris_ids, pagination=None)

@app.route('/shop')
def shop():
    favoris_ids = [f.product_id for f in current_user.favorites] if current_user.is_authenticated else []
    
    # 1. Récupérer les paramètres de l'URL
    page = request.args.get('page', 1, type=int)
    categorie = request.args.get('categorie', 'Toutes', type=str)
    prix_max = request.args.get('prix_max', 1000, type=float)
    
    # 2. Construire la requête SQLAlchemy avec filtres
    query = Product.query
    
    if categorie != 'Toutes':
        query = query.filter(Product.categorie == categorie)
        
    # Filtre sur le prix (on convertit le texte en float pour la comparaison)
    # SQLite est un peu capricieux avec les types, on utilise cast
    from sqlalchemy import cast, Float
    query = query.filter(cast(Product.prix, Float) <= prix_max)
    
    # 3. Paginer les résultats (6 produits par page)
    pagination = query.paginate(page=page, per_page=6, error_out=False)
    produits = pagination.items
    
    return render_template('index.html', produits=produits, taille_panier=CartItem.query.count(), vue="shop", favoris_ids=favoris_ids, pagination=pagination, categorie_actuelle=categorie, prix_max_actuel=prix_max)

@app.route('/today')
def today():
    favoris_ids = [f.product_id for f in current_user.favorites] if current_user.is_authenticated else []
    produits = Product.query.order_by(Product.id.desc()).limit(3).all()
    return render_template('index.html', produits=produits, taille_panier=CartItem.query.count(), vue="today", favoris_ids=favoris_ids, pagination=None)

# --- ROUTE PROFIL ---
@app.route('/profile')
@login_required
def profile():
    commandes = Order.query.filter_by(user_id=current_user.id).order_by(Order.date_commande.desc()).all()
    return render_template('profile.html', commandes=commandes)

# --- TOUTES LES AUTRES ROUTES (API, AUTH, PANIER, CHAT, CHECKOUT) ---
@app.route('/api/toggle_favori/<int:product_id>', methods=['POST'])
@login_required
def toggle_favori(product_id):
    favori = Favorite.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    if favori:
        db.session.delete(favori); db.session.commit(); return jsonify({"statut": "retiré"})
    else:
        db.session.add(Favorite(user_id=current_user.id, product_id=product_id)); db.session.commit(); return jsonify({"statut": "ajouté"})

@app.route('/api/avis/<int:product_id>', methods=['GET'])
def get_avis(product_id):
    reviews = Review.query.filter_by(product_id=product_id).order_by(Review.date.desc()).all()
    return jsonify([{"auteur": r.user.email.split('@')[0], "rating": r.rating, "commentaire": r.commentaire, "date": r.date.strftime('%d/%m/%Y')} for r in reviews])

@app.route('/api/ajouter_avis', methods=['POST'])
@login_required
def ajouter_avis():
    data = request.get_json()
    db.session.add(Review(product_id=data.get('product_id'), user_id=current_user.id, rating=int(data.get('rating')), commentaire=data.get('commentaire')))
    db.session.commit(); return jsonify({"statut": "succès"})

@app.route('/api/checkout', methods=['POST'])
@login_required
def checkout():
    items = CartItem.query.all()
    if not items: return jsonify({"statut": "erreur", "message": "Panier vide."})
    total = sum(float(i.product.prix.replace(',', '')) for i in items)
    commande = Order(user_id=current_user.id, total=total)
    db.session.add(commande); db.session.commit()
    for item in items: db.session.add(OrderItem(order_id=commande.id, product_id=item.product_id))
    CartItem.query.delete(); db.session.commit()
    return jsonify({"statut": "succès", "order_id": commande.id})

@app.route('/admin')
@login_required
def admin_dashboard():
    if current_user.role != 'admin': return "Accès refusé", 403
    return render_template('admin.html', produits=Product.query.all())

@app.route('/api/admin/ajouter_produit', methods=['POST'])
@login_required
def admin_ajouter_produit():
    if current_user.role != 'admin': return jsonify({"statut": "erreur"}), 403
    data = request.get_json()
    # On récupère l'ordre (s'il n'est pas fourni, on met 99 par défaut)
    ordre_val = int(data.get('ordre', 99)) 
    db.session.add(Product(
        nom=data.get('nom'), 
        prix=data.get('prix'), 
        image=data.get('image'), 
        categorie=data.get('categorie'),
        ordre=ordre_val
    ))
    db.session.commit(); return jsonify({"statut": "succès"})

@app.route('/api/admin/supprimer_produit/<int:id>', methods=['POST'])
@login_required
def admin_supprimer_produit(id):
    if current_user.role != 'admin': return jsonify({"statut": "erreur"}), 403
    produit = Product.query.get(id)
    if produit:
        CartItem.query.filter_by(product_id=id).delete()
        Review.query.filter_by(product_id=id).delete()
        Favorite.query.filter_by(product_id=id).delete()
        db.session.delete(produit); db.session.commit()
    return jsonify({"statut": "supprimé"})

@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    if User.query.filter_by(email=data.get('email')).first(): return jsonify({"statut": "erreur", "message": "Email déjà utilisé."})
    new_user = User(email=data.get('email'), password_hash=generate_password_hash(data.get('password'), method='pbkdf2:sha256'))
    db.session.add(new_user); db.session.commit(); login_user(new_user); return jsonify({"statut": "succès"})

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    user = User.query.filter_by(email=data.get('email')).first()
    if user and check_password_hash(user.password_hash, data.get('password')):
        login_user(user); return jsonify({"statut": "succès"})
    return jsonify({"statut": "erreur", "message": "Identifiants incorrects."})

@app.route('/api/logout')
def logout():
    logout_user(); return redirect('/')

@app.route('/api/panier', methods=['GET'])
def voir_panier():
    items = CartItem.query.all()
    panier = [{"panier_id": i.id, "nom": i.product.nom, "prix": i.product.prix, "image": i.product.image} for i in items]
    total = sum(float(i.product.prix.replace(',', '')) for i in items)
    return jsonify({"items": panier, "total": round(total, 2)})

@app.route('/api/ajouter', methods=['POST'])
def ajouter_au_panier():
    produit = Product.query.filter_by(nom=request.get_json().get('nom')).first()
    if produit:
        db.session.add(CartItem(product_id=produit.id)); db.session.commit()
        return jsonify({"statut": "succès", "taille": CartItem.query.count()})
    return jsonify({"statut": "erreur"}), 400

@app.route('/api/supprimer/<int:item_id>', methods=['POST'])
def supprimer_article(item_id):
    item = CartItem.query.get(item_id)
    if item: db.session.delete(item); db.session.commit()
    return jsonify({"statut": "supprimé"})

@app.route('/chat', methods=['POST'])
def chat():
    data = request.get_json()
    catalogue = "".join([f"- {p.nom} : {p.prix}$\n" for p in Product.query.all()])
    try:
        completion = client.chat.completions.create(
            messages=[{"role": "system", "content": f"Catalogue: {catalogue}"}, {"role": "user", "content": data.get('message')}],
            model="llama-3.3-70b-versatile",
        )
        return jsonify({"reponse": completion.choices[0].message.content})
    except: return jsonify({"reponse": "Je suis en maintenance."})

if __name__ == '__main__':
    app.run(debug=True)
import os, sqlite3, json
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, abort
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-this-secret")
DB = os.environ.get("DATABASE_PATH", os.path.join(os.path.dirname(__file__), "cars.db"))
ADMIN_USER = os.environ.get("ADMIN_USER", "admin66")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin64")

CARS = [
    ("Toyota Camry", "sedan", 325000000, "2024", "Avtomat · Benzin", "Komfort va ishonchlilik."),
    ("Chevrolet Malibu", "sedan", 410000000, "2024", "Avtomat · Benzin", "Shahar uchun zamonaviy sedan."),
    ("Hyundai Sonata", "sedan", 365000000, "2023", "Avtomat · Gibrid", "Tejamkor va qulay."),
    ("Kia K5", "sedan", 345000000, "2024", "Avtomat · Benzin", "Sport uslubidagi sedan."),
    ("Mercedes-Benz E-Class", "premium", 780000000, "2023", "Avtomat · Benzin", "Premium toifadagi avtomobil."),
    ("BMW 5 Series", "premium", 825000000, "2024", "Avtomat · Benzin", "Dinamika va zamonaviy texnologiya."),
    ("Chevrolet Cobalt", "sedan", 145000000, "2024", "Avtomat · Benzin", "Kundalik foydalanish uchun."),
    ("Ford F-150", "truck", 690000000, "2023", "Avtomat · Benzin", "Kuchli pikap."),
    ("Isuzu NPR", "truck", 390000000, "2022", "Mexanika · Dizel", "Yuk tashish uchun ishchi transport."),
    ("Volvo FH", "truck", 1150000000, "2023", "Avtomat · Dizel", "Uzoq masofaga mo‘ljallangan yuk mashinasi."),
    ("MAN TGX", "truck", 980000000, "2022", "Avtomat · Dizel", "Og‘ir yuklar uchun."),
    ("Chevrolet Tahoe", "suv", 920000000, "2024", "Avtomat · Benzin", "Katta oilalar uchun SUV."),
    ("Hyundai Tucson", "suv", 390000000, "2024", "Avtomat · Benzin", "Shahar va sayohat uchun."),
    ("Kia Sportage", "suv", 370000000, "2024", "Avtomat · Benzin", "Zamonaviy krossover."),
    ("Toyota Land Cruiser", "suv", 1450000000, "2023", "Avtomat · Benzin", "Yo‘ltanlamas afsonasi."),
    ("Yamaha MT-07", "moto", 105000000, "2023", "Mexanika · Benzin", "Yengil va chaqqon mototsikl."),
    ("Honda CB500F", "moto", 85000000, "2022", "Mexanika · Benzin", "Kundalik yurish uchun moto."),
    ("BMW R 1250 GS", "moto", 245000000, "2023", "Mexanika · Benzin", "Sayohat uchun mototsikl."),
    ("Tesla Model 3", "electric", 430000000, "2024", "Avtomat · Elektr", "Elektr quvvati va texnologiya."),
    ("BYD Song Plus", "electric", 345000000, "2024", "Avtomat · Gibrid", "Tejamkor zamonaviy krossover."),
    ("Volkswagen ID.4", "electric", 420000000, "2023", "Avtomat · Elektr", "Oilaviy elektr avtomobil."),
    ("Mercedes Sprinter", "van", 520000000, "2023", "Avtomat · Dizel", "Yo‘lovchi va yuk tashish uchun."),
    ("Hyundai Staria", "van", 480000000, "2024", "Avtomat · Dizel", "Keng salonli miniven."),
    ("Chevrolet Damas", "van", 95000000, "2023", "Mexanika · Benzin", "Ixcham va amaliy."),
]

def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users (
          id INTEGER PRIMARY KEY AUTOINCREMENT, phone TEXT UNIQUE NOT NULL,
          password_hash TEXT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS cars (
          id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, category TEXT NOT NULL,
          price INTEGER NOT NULL, year TEXT, specs TEXT, description TEXT, image TEXT,
          available INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS orders (
          id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, customer_phone TEXT NOT NULL,
          items TEXT NOT NULL, total INTEGER NOT NULL, address TEXT NOT NULL,
          latitude REAL, longitude REAL, status TEXT NOT NULL DEFAULT 'Yangi',
          payment_status TEXT NOT NULL DEFAULT 'To‘lov kutilmoqda',
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)
        count = c.execute("SELECT COUNT(*) n FROM cars").fetchone()["n"]
        if count == 0:
            c.executemany("INSERT INTO cars(name,category,price,year,specs,description) VALUES(?,?,?,?,?,?)", CARS)

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Davom etish uchun telefon raqamingiz orqali kiring.", "info")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper

def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return wrapper

@app.context_processor
def shared():
    return {"cart_count": sum(int(v) for v in session.get("cart", {}).values()),
            "current_user": session.get("phone")}

@app.route("/")
def index():
    if not session.get("user_id"):
        return redirect(url_for("register"))
    category = request.args.get("category", "")
    search = request.args.get("q", "").strip()
    with db() as c:
        sql, args = "SELECT * FROM cars WHERE available=1", []
        if category:
            sql += " AND category=?"; args.append(category)
        if search:
            sql += " AND (name LIKE ? OR description LIKE ?)"; args += [f"%{search}%", f"%{search}%"]
        cars = c.execute(sql + " ORDER BY id DESC", args).fetchall()
        featured = c.execute("SELECT * FROM cars WHERE available=1 ORDER BY id LIMIT 4").fetchall()
    return render_template("index.html", cars=cars, featured=featured, category=category, q=search)

@app.route("/car/<int:car_id>")
def car_detail(car_id):
    with db() as c:
        car = c.execute("SELECT * FROM cars WHERE id=? AND available=1", (car_id,)).fetchone()
        related = c.execute("SELECT * FROM cars WHERE available=1 AND id!=? LIMIT 4", (car_id,)).fetchall()
    if not car:
        abort(404)
    return render_template("car_detail.html", car=car, related=related)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        if len("".join(ch for ch in phone if ch.isdigit())) < 9 or len(password) < 6:
            flash("Telefon raqami to‘g‘ri bo‘lsin, parol esa kamida 6 belgidan iborat bo‘lsin.", "error")
        else:
            try:
                with db() as c:
                    c.execute("INSERT INTO users(phone,password_hash) VALUES(?,?)",
                              (phone, generate_password_hash(password)))
                flash("Hisob yaratildi. Endi tizimga kiring.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("Bu telefon raqami avval ro‘yxatdan o‘tgan.", "error")
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        phone, password = request.form.get("phone", "").strip(), request.form.get("password", "")
        with db() as c:
            user = c.execute("SELECT * FROM users WHERE phone=?", (phone,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"], session["phone"], session["cart"] = user["id"], user["phone"], {}
            return redirect(url_for("index"))
        flash("Telefon raqami yoki parol noto‘g‘ri.", "error")
    return render_template("auth.html", mode="login")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.post("/cart/add/<int:car_id>")
def cart_add(car_id):
    with db() as c:
        car = c.execute("SELECT id FROM cars WHERE id=? AND available=1", (car_id,)).fetchone()
    if not car:
        flash("Bu avtomobil hozir mavjud emas.", "error")
    else:
        cart = session.get("cart", {})
        key = str(car_id)
        cart[key] = min(20, int(cart.get(key, 0)) + 1)
        session["cart"] = cart
        flash("Avtomobil savatchaga qo‘shildi.", "success")
    return redirect(request.referrer or url_for("index"))

@app.route("/cart")
def cart():
    cart_data, total = [], 0
    with db() as c:
        for car_id, qty in session.get("cart", {}).items():
            car = c.execute("SELECT * FROM cars WHERE id=? AND available=1", (int(car_id),)).fetchone()
            if car:
                subtotal = car["price"] * int(qty); total += subtotal
                cart_data.append({"car": car, "qty": int(qty), "subtotal": subtotal})
    return render_template("cart.html", items=cart_data, total=total)

@app.post("/cart/update")
def cart_update():
    cart = session.get("cart", {})
    for key, value in request.form.items():
        if key.startswith("qty_"):
            car_id = key[4:]
            try: qty = int(value)
            except ValueError: qty = 1
            if qty <= 0: cart.pop(car_id, None)
            else: cart[car_id] = min(20, qty)
    session["cart"] = cart
    return redirect(url_for("cart"))

@app.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    cart_data, total = [], 0
    with db() as c:
        for car_id, qty in session.get("cart", {}).items():
            car = c.execute("SELECT * FROM cars WHERE id=? AND available=1", (int(car_id),)).fetchone()
            if car:
                subtotal = car["price"] * int(qty); total += subtotal
                cart_data.append({"car": car, "qty": int(qty), "subtotal": subtotal})
    if not cart_data:
        flash("Savatchangiz bo‘sh.", "info"); return redirect(url_for("cart"))
    if request.method == "POST":
        address = request.form.get("address", "").strip()
        lat, lon = request.form.get("latitude", ""), request.form.get("longitude", "")
        if not address or not lat or not lon:
            flash("Yetkazib berish manzilini va xaritada nuqtani belgilang.", "error")
        elif request.form.get("payment_method") != "plastic":
            flash("Faqat plastik karta orqali to‘lov tanlanishi mumkin.", "error")
        elif request.form.get("payment_confirm") != "yes":
            flash("Demo buyurtmani tasdiqlash katagini belgilang.", "error")
        else:
            # Demo order only. No card number/CVV is collected or charged.
            with db() as c:
                cur = c.execute("""INSERT INTO orders(user_id,customer_phone,items,total,address,latitude,longitude,payment_status)
                  VALUES(?,?,?,?,?,?,?,'Demo: to‘lov ulanmagan')""",
                  (session["user_id"], session["phone"],
                   json.dumps([{"name": x["car"]["name"], "qty": x["qty"], "price": x["car"]["price"]} for x in cart_data], ensure_ascii=False),
                   total, address, float(lat), float(lon)))
                order_id = cur.lastrowid
            session["cart"] = {}
            return render_template("order_success.html", order_id=order_id, total=total)
    return render_template("checkout.html", items=cart_data, total=total)

@app.route("/my-orders")
@login_required
def my_orders():
    with db() as c:
        orders = c.execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC", (session["user_id"],)).fetchall()
    return render_template("my_orders.html", orders=orders)

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if request.form.get("username") == ADMIN_USER and request.form.get("password") == ADMIN_PASSWORD:
            session["is_admin"] = True
            return redirect(url_for("admin"))
        flash("Admin login yoki parol noto‘g‘ri.", "error")
    return render_template("admin_login.html")

@app.route("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    return redirect(url_for("index"))

@app.route("/admin")
@admin_required
def admin():
    with db() as c:
        orders = c.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
        cars = c.execute("SELECT * FROM cars ORDER BY id DESC").fetchall()
    return render_template("admin.html", orders=orders, cars=cars)

@app.post("/admin/order/<int:order_id>")
@admin_required
def admin_order_update(order_id):
    status = request.form.get("status", "Yangi")
    payment = request.form.get("payment_status", "To‘lov kutilmoqda")
    if status not in ["Yangi", "Tasdiqlandi", "Yetkazilmoqda", "Yakunlandi", "Bekor qilindi"]:
        abort(400)
    if payment not in ["To‘lov kutilmoqda", "To‘landi", "Qaytarildi", "Demo: to‘lov ulanmagan"]:
        abort(400)
    with db() as c:
        c.execute("UPDATE orders SET status=?,payment_status=? WHERE id=?", (status, payment, order_id))
    flash("Buyurtma yangilandi.", "success")
    return redirect(url_for("admin") + "#orders")

@app.post("/admin/car/add")
@admin_required
def admin_car_add():
    name = request.form.get("name", "").strip()
    category = request.form.get("category", "")
    try: price = int(request.form.get("price", "0"))
    except ValueError: price = 0
    if not name or category not in ["sedan","suv","truck","moto","premium","electric","van"] or price <= 0:
        flash("Mashina ma’lumotlarini tekshiring.", "error")
    else:
        with db() as c:
            c.execute("INSERT INTO cars(name,category,price,year,specs,description) VALUES(?,?,?,?,?,?)",
                      (name, category, price, request.form.get("year","2024"), request.form.get("specs","Avtomat"), request.form.get("description","Yangi avtomobil")))
        flash("Mashina katalogga qo‘shildi.", "success")
    return redirect(url_for("admin") + "#cars")

@app.post("/admin/car/<int:car_id>/price")
@admin_required
def admin_car_price(car_id):
    try: price = int(request.form.get("price", "0"))
    except ValueError: price = 0
    if price <= 0:
        flash("Narx musbat son bo‘lishi kerak.", "error")
    else:
        with db() as c: c.execute("UPDATE cars SET price=? WHERE id=?", (price, car_id))
        flash("Mashina narxi yangilandi.", "success")
    return redirect(url_for("admin") + "#cars")

@app.post("/admin/car/<int:car_id>/toggle")
@admin_required
def admin_car_toggle(car_id):
    with db() as c: c.execute("UPDATE cars SET available=1-available WHERE id=?", (car_id,))
    return redirect(url_for("admin") + "#cars")

@app.get("/health")
def health():
    return {"status": "ok"}

init_db()
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)), debug=False)

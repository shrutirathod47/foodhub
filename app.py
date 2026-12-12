from flask import Flask, render_template, request, redirect, url_for, session
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
from dotenv import load_dotenv

load_dotenv(r"D:\foodhub\.env")

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")

print("SECRET KEY LOADED:", bool(app.secret_key))
print("ENV FILE:", os.path.exists(r"D:\foodhub\.env"))

# Image Upload Settings
UPLOAD_FOLDER = "static/uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="foodhub_db"
    )


@app.route("/")
def home():

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("""
        SELECT foods.*,
        COALESCE((
            SELECT ROUND(AVG(rating), 1)
            FROM food_ratings
            WHERE food_id = foods.id
        ), 0) AS avg_rating,

        (
            SELECT COUNT(*)
            FROM food_ratings
            WHERE food_id = foods.id
        ) AS rating_count

        FROM foods
        ORDER BY id DESC
    """)

    foods = cursor.fetchall()
    cursor.execute("""
    SELECT food_id, user_email, review, created_at
    FROM food_reviews
    ORDER BY id DESC
    """)

    reviews = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template("index.html", foods=foods, reviews=reviews)


@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        db = get_db_connection()
        cursor = db.cursor()

        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()

        cursor.close()
        db.close()

        if user and check_password_hash(user[3], password):

            session["user_name"] = user[1]
            session["user_email"] = user[2]
            session["user_role"] = user[4]

            if user[4] == "admin":
                return redirect("/admin")
            else:
                return redirect("/welcome")

        else:
            return "Invalid Email or Password!"

    return render_template("login.html")

@app.route("/contact", methods=["POST"])
def contact():

    name = request.form["name"]
    email = request.form["email"]
    message = request.form["message"]

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute(
        "INSERT INTO contact_messages (name, email, message) VALUES (%s, %s, %s)",
        (name, email, message)
    )

    db.commit()
    cursor.close()
    db.close()

    return redirect("/#contact")

@app.route("/delete_message/<int:message_id>", methods=["POST"])
def delete_message(message_id):

    if "user_role" not in session or session["user_role"] != "admin":
        return redirect("/login")

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute(
        "DELETE FROM contact_messages WHERE id = %s",
        (message_id,)
    )

    db.commit()

    cursor.close()
    db.close()

    return redirect("/admin")


@app.route("/place_order", methods=["POST"])
def place_order():

    if "user_email" not in session:
        return redirect("/login")

    customer_name = session["user_name"]
    customer_email = session["user_email"]

    food_items = request.form["food_items"]
    total_amount = request.form["total_amount"]

    payment_method = request.form.get("payment_method", "COD")

    if payment_method == "UPI Demo":
        payment_status = "Paid (Demo)"
    else:
        payment_status = "Pending"

    db = get_db_connection()
    cursor = db.cursor()

    
    cursor.execute(
    """INSERT INTO orders
    (customer_name, customer_email, food_items, total_amount, payment_method, payment_status)
    VALUES (%s, %s, %s, %s, %s, %s)""",
    (customer_name, customer_email, food_items, total_amount,
     payment_method, payment_status)
)


    db.commit()
    order_id = cursor.lastrowid
    cursor.execute("SELECT order_date FROM orders WHERE id = %s",
    (order_id,))

    order_date = cursor.fetchone()[0]
    cursor.close()
    db.close()

    if payment_method == "UPI Demo":
        return redirect("/payment_success")

    return render_template(
    "order_success.html",
    name=customer_name,
    food_items=food_items,
    total_amount=total_amount,
    order_id=order_id,
    order_date=order_date,
    payment_method=payment_method,
    payment_status=payment_status
)
   
@app.route("/my_orders")
def my_orders():

    if "user_email" not in session:
        return redirect("/login")

    db = get_db_connection()
    cursor = db.cursor()

    print("SESSION EMAIL:", session["user_email"])
    print("SESSION NAME:", session["user_name"])

    cursor.execute(
    """SELECT id, customer_email, food_items, total_amount,
    order_date, order_status, payment_method, payment_status
    FROM orders
    WHERE customer_email = %s
    ORDER BY id DESC""",
    (session["user_email"],)
)

    orders = cursor.fetchall()
    print("ORDERS DATA:", orders)

    cursor.close()
    db.close()

    return render_template(
        "my_orders.html",
        orders=orders,
        name=session["user_name"]
    )    
    

@app.route("/welcome")
def welcome():

    if "user_name" not in session:
        return redirect("/login")

    return render_template(
        "welcome.html",
        name=session["user_name"]
    )
@app.route("/profile")
def profile():

    if "user_email" not in session:
        return redirect("/login")

    return render_template(
        "profile.html",
        name=session["user_name"],
        email=session["user_email"]
    )


@app.route("/edit_profile", methods=["GET", "POST"])
def edit_profile():

    if "user_email" not in session:
        return redirect("/login")

    if request.method == "POST":

        new_name = request.form["name"]

        db = get_db_connection()
        cursor = db.cursor()

        cursor.execute(
            "UPDATE users SET name = %s WHERE email = %s",
            (new_name, session["user_email"])
        )

        db.commit()
        cursor.close()
        db.close()

        session["user_name"] = new_name

        return redirect("/profile")

    return render_template("edit_profile.html", name=session["user_name"])



@app.route("/admin")
def admin():

    if "user_role" not in session or session["user_role"] != "admin":
        return redirect("/login")

    db = get_db_connection()
    cursor = db.cursor()

    # All Users
    cursor.execute("SELECT id, name, email, role FROM users")
    users = cursor.fetchall()

    # All Orders
    cursor.execute("SELECT id, customer_name, customer_email, food_items, total_amount, order_date, order_status, payment_method, payment_status FROM orders ORDER BY id DESC")
    orders = cursor.fetchall()

    # All Contact Messages
    cursor.execute("SELECT * FROM contact_messages ORDER BY id DESC")
    messages = cursor.fetchall()

    # Total Users
    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]

    # Total Foods
    cursor.execute("SELECT COUNT(*) FROM foods")
    total_foods = cursor.fetchone()[0]

    # Total Orders
    cursor.execute("SELECT COUNT(*) FROM orders")
    total_orders = cursor.fetchone()[0]

    # Total Sales
    cursor.execute("SELECT COALESCE(SUM(total_amount), 0) FROM orders WHERE order_status = 'Delivered'")
    total_sales = cursor.fetchone()[0]

    cursor.close()
    db.close()

    return render_template(
        "admin.html",
        users=users,
        orders=orders,
        total_users=total_users,
        total_foods=total_foods,
        total_orders=total_orders,
        total_sales=total_sales,
        messages=messages
    )




@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")



@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        hashed_password = generate_password_hash(password)

        db = get_db_connection()
        cursor = db.cursor()

        cursor.execute(
            "INSERT INTO users (name, email, password) VALUES (%s, %s, %s)",
            (name, email, hashed_password)
        )

        db.commit()

        cursor.close()
        db.close()

        return redirect("/login")

    return render_template("register.html")

@app.route("/update_order/<int:order_id>", methods=["POST"])
def update_order(order_id):

    # Only Admin can update order status
    if "user_role" not in session or session["user_role"] != "admin":
        return redirect("/login")

    status = request.form.get("status")

    # Allowed statuses
    
    allowed_statuses = [
    "Pending",
    "Confirmed",
    "Preparing",
    "Out for Delivery",
    "Delivered",
    "Cancelled"
]

    if status not in allowed_statuses:
        return redirect("/admin")

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute(
        "UPDATE orders SET order_status = %s WHERE id = %s",
        (status, order_id)
    )

    db.commit()

    cursor.close()
    db.close()

    return redirect("/admin")


@app.route("/cancel_order/<int:order_id>", methods=["POST"])
def cancel_order(order_id):

    if "user_email" not in session:
        return redirect("/login")

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute(
        "UPDATE orders SET order_status = 'Cancelled' WHERE id = %s AND customer_email = %s AND order_status = 'Pending'",
        (order_id, session["user_email"])
    )

    db.commit()
    cursor.close()
    db.close()

    return redirect("/my_orders")





@app.route("/add_food", methods=["GET", "POST"])
def add_food():

    if "user_role" not in session or session["user_role"] != "admin":
        return redirect("/login")

    if request.method == "POST":

        food_name = request.form["food_name"]
        price = request.form["price"]
        category = request.form["category"]
        description = request.form["description"]

        image = request.files.get("image")
        image_filename = None

        if image and image.filename != "":
            if allowed_file(image.filename):
                image_filename = secure_filename(image.filename)
                image.save(os.path.join(app.config["UPLOAD_FOLDER"], image_filename))
            else:
                return "Only JPG, PNG, JPEG and GIF images are allowed!"

        db = get_db_connection()
        cursor = db.cursor()

        cursor.execute(
            """INSERT INTO foods
            (food_name, price, category, description, image)
            VALUES (%s, %s, %s, %s, %s)""",
            (food_name, price, category, description, image_filename)
        )

        db.commit()

        cursor.close()
        db.close()

        return "Food Added Successfully!"

    return render_template("add_food.html")


@app.route("/manage_food")
def manage_food():

    if "user_role" not in session or session["user_role"] != "admin":
        return redirect("/login")

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("SELECT * FROM foods")
    foods = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template("manage_food.html", foods=foods)

@app.route("/edit_food/<int:food_id>", methods=["GET", "POST"])
def edit_food(food_id):

    if "user_role" not in session or session["user_role"] != "admin":
        return redirect("/login")

    db = get_db_connection()
    cursor = db.cursor()

    if request.method == "POST":

        food_name = request.form["food_name"]
        price = request.form["price"]
        category = request.form["category"]
        description = request.form["description"]

        image = request.files.get("image")

        if image and image.filename != "":

            if allowed_file(image.filename):

                image_filename = secure_filename(image.filename)

                image.save(os.path.join(
                    app.config["UPLOAD_FOLDER"],
                    image_filename
                ))

                cursor.execute(
                    """UPDATE foods
                    SET food_name=%s, price=%s, category=%s,
                    description=%s, image=%s
                    WHERE id=%s""",
                    (food_name, price, category,
                     description, image_filename, food_id)
                )

            else:
                cursor.close()
                db.close()
                return "Only JPG, PNG, JPEG and GIF images are allowed!"

        else:

            cursor.execute(
                """UPDATE foods
                SET food_name=%s, price=%s, category=%s,
                description=%s
                WHERE id=%s""",
                (food_name, price, category, description, food_id)
            )

        db.commit()

        cursor.close()
        db.close()

        return redirect("/manage_food")

    cursor.execute("SELECT * FROM foods WHERE id=%s", (food_id,))
    food = cursor.fetchone()

    cursor.close()
    db.close()

    return render_template("edit_food.html", food=food)


@app.route("/delete_food/<int:food_id>", methods=["POST"])
def delete_food(food_id):

    if "user_role" not in session or session["user_role"] != "admin":
        return redirect("/login")

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute(
        "DELETE FROM foods WHERE id = %s",
        (food_id,)
    )

    db.commit()

    cursor.close()
    db.close()

    return redirect("/manage_food")

@app.route("/rate_food", methods=["POST"])
def rate_food():

    if "user_email" not in session:
        return redirect("/login")

    food_id = request.form["food_id"]
    rating = int(request.form["rating"])

    if rating < 1 or rating > 5:
        return redirect("/")

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("""
    INSERT INTO food_ratings (food_id, user_email, rating)
    VALUES (%s, %s, %s)
    ON DUPLICATE KEY UPDATE rating = VALUES(rating)""", (food_id, session["user_email"], rating))

    db.commit()
    cursor.close()
    db.close()

    return redirect("/")


@app.route("/add_review", methods=["POST"])
def add_review():

    if "user_email" not in session:
        return redirect("/login")

    food_id = request.form["food_id"]
    review = request.form["review"]

    if not review.strip():
        return redirect("/")

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute(
        "INSERT INTO food_reviews (food_id, user_email, review) VALUES (%s, %s, %s)",
        (food_id, session["user_email"], review)
    )

    db.commit()
    cursor.close()
    db.close()

    return redirect("/")
@app.route("/edit_review/<int:review_id>", methods=["POST"])
def edit_review(review_id):

    if "user_email" not in session:
        return redirect("/login")

    review = request.form["review"]

    if not review.strip():
        return redirect("/")

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("""
        UPDATE food_reviews
        SET review = %s
        WHERE id = %s AND user_email = %s
    """, (review, review_id, session["user_email"]))

    db.commit()
    cursor.close()
    db.close()

    return redirect("/")

@app.route("/delete_review/<int:review_id>", methods=["POST"])
def delete_review(review_id):

    if "user_email" not in session:
        return redirect("/login")

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("""
        DELETE FROM food_reviews
        WHERE id = %s AND user_email = %s
    """, (review_id, session["user_email"]))

    db.commit()
    cursor.close()
    db.close()

    return redirect("/")
@app.route("/payment_success")
def payment_success():
    return render_template("payment_success.html")


@app.route("/admin/invoice/<int:order_id>")
def admin_invoice(order_id):

    if "user_role" not in session or session["user_role"] != "admin":
        return redirect("/login")

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("""
        SELECT id, customer_name, customer_email,
               food_items, total_amount, order_date,
               order_status, payment_method, payment_status
        FROM orders
        WHERE id = %s
    """, (order_id,))

    order = cursor.fetchone()

    cursor.close()
    db.close()

    if order is None:
        return "Order Not Found"

    return render_template("invoice.html", order=order)


@app.route("/invoice/<int:order_id>")
def customer_invoice(order_id):

    if "user_email" not in session:
        return redirect("/login")

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("""
        SELECT id, customer_name, customer_email,
               food_items, total_amount, order_date,
               order_status, payment_method, payment_status
        FROM orders
        WHERE id = %s AND customer_email = %s
    """, (order_id, session["user_email"]))

    order = cursor.fetchone()

    cursor.close()
    db.close()

    if order is None:
        return "Order Not Found"

    return render_template("invoice.html", order=order)



if __name__ == "__main__":
    app.run(debug=True)
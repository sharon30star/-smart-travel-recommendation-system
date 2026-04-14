from flask import Flask, render_template, request, redirect, url_for, session
import mysql.connector
from mysql.connector import errors
from flask import Flask, render_template, request, redirect, url_for, session, flash

app = Flask(__name__)
app.secret_key = "your_secret_key_here"   # ✅ required for session

# Database connection
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",   # leave empty if you didn’t set a password
    database="travel_db"
)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE username=%s AND password=%s", (username, password))
        user = cursor.fetchone()
        cursor.close()

        if user:
            # ✅ store user ID in session so bookings work
            session['user_id'] = user['id']
            flash("Welcome back, " + username + "!")  # optional success message
            return redirect('/recommendation')
        else:
            return "Invalid credentials"
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        email = request.form['email']

        cursor = db.cursor()
        try:
            cursor.execute(
                "INSERT INTO users (username, password, email) VALUES (%s, %s, %s)",
                (username, password, email)
            )
            db.commit()
            cursor.close()
            return redirect('/login')
        except errors.IntegrityError:
            return "Username or email already exists. Please choose another."
    return render_template('signup.html')

@app.route('/flights')
def flights():
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM flights")
    flights = cursor.fetchall()
    cursor.close()
    return render_template('flights.html', flights=flights)

@app.route('/book/<int:flight_id>', methods=['POST'])
def book_flight(flight_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']
    seat = request.form['seat']

    cursor = db.cursor()
    cursor.execute("INSERT INTO bookings (user_id, flight_id, seat_number) VALUES (%s, %s, %s)",
                   (user_id, flight_id, seat))
    db.commit()
    cursor.close()

    flash("✅ Flight booked successfully! Seat " + seat)
    return redirect(url_for('my_bookings'))

@app.route('/my_bookings')
def my_bookings():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    cursor = db.cursor(dictionary=True)
    cursor.execute("""
        SELECT b.id, f.airline, f.origin, f.destination, f.price,
               b.booking_date, b.status, b.seat_number
        FROM bookings b
        JOIN flights f ON b.flight_id = f.id
        WHERE b.user_id = %s
    """, (session['user_id'],))
    bookings = cursor.fetchall()
    cursor.close()
    return render_template('bookings.html', bookings=bookings)
@app.route('/cancel_booking/<int:booking_id>', methods=['POST'])
def cancel_booking(booking_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    cursor = db.cursor()
    cursor.execute(
        "UPDATE bookings SET status = %s WHERE id = %s AND user_id = %s",
        ('Cancelled', booking_id, session['user_id'])
    )
    db.commit()
    cursor.close()
    return redirect(url_for('my_bookings'))
@app.route('/recommendation')
def recommendation():
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM destinations")
    destinations = cursor.fetchall()
    cursor.close()
    return render_template('recommendation.html', destinations=destinations)

if __name__ == "__main__":
    app.run(debug=True)
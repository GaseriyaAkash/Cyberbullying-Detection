from flask import Flask, render_template, request, redirect, session, jsonify, flash, url_for
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash
import re

app = Flask(__name__)
app.secret_key = 'your_secret_key'

# ✅ MySQL config
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'Rahul7016'
app.config['MYSQL_DB'] = 'user_db'
mysql = MySQL(app)

# ✅ Bad word list
BAD_WORDS = {"fuck", "shit", "bitch", "madharchod", "bhenchod"}

# ✅ Count bad words in text
def count_bad_words(text):
    tokens = re.findall(r'\b\w+\b', text.lower())
    return sum(1 for w in tokens if w in BAD_WORDS)

# ✅ Home page
@app.route('/')
def home():
    return render_template('mainpage.html')

# ✅ Register page
@app.route('/register')
def register():
    return render_template('Registerpage.html')

# ✅ Handle registration
@app.route('/register', methods=['POST'])
def handle_register():
    email = request.form['email']
    username = request.form['username']
    password = request.form['password']
    cpassword = request.form['cpassword']

    if password != cpassword:
        flash("Passwords do not match.")
        return redirect('/register')

    hashed_password = generate_password_hash(password)
    cur = mysql.connection.cursor()
    cur.execute("INSERT INTO users (email, username, password) VALUES (%s, %s, %s)",
                (email, username, hashed_password))
    mysql.connection.commit()
    cur.close()

    flash("Registered successfully!")
    return redirect('/signin')

# ✅ Signin page
@app.route('/signin')
def signin():
    return render_template('SignIn.html')

# ✅ Handle login
@app.route('/login', methods=['POST'])
def login():
    email = request.form['email']
    password = request.form['password']

    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM users WHERE email = %s", (email,))
    user = cur.fetchone()
    cur.close()

    if user and check_password_hash(user[3], password):
        session['username'] = user[2]  # username
        session['email'] = user[1]     # email
        flash("Login successful!")
        return redirect('/profile')
    else:
        flash("Invalid email or password.")
        return redirect('/signin')

# ✅ Profile page
@app.route('/profile')
def profile():
    if 'username' in session and 'email' in session:
        return render_template('profile.html', username=session['username'], email=session['email'])
    else:
        flash("Please log in first.")
        return redirect('/signin')

# ✅ Logout
@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect('/signin')

# ✅ Dashboard route
@app.route('/dashboard')
def dashboard():
    if 'username' not in session:
        flash("Please log in first.")
        return redirect('/signin')

    cur = mysql.connection.cursor()

    # Count bad words
    cur.execute("SELECT SUM(bad_words) FROM messages")
    total_bad_words = cur.fetchone()[0] or 0

    # Count total words
    cur.execute("SELECT content FROM messages")
    messages = cur.fetchall()
    total_words = sum(len(msg[0].split()) for msg in messages)

    # Detection Accuracy
    detection_accuracy = round((total_bad_words / total_words) * 100, 2) if total_words > 0 else 0.0

    # Prevention Success = Number of messages flagged with bad words
    cur.execute("SELECT COUNT(*) FROM messages WHERE bad_words > 0")
    flagged_messages = cur.fetchone()[0] or 0

    # Total messages that were analyzed
    cur.execute("SELECT COUNT(*) FROM messages")
    total_messages = cur.fetchone()[0] or 1  # avoid division by zero

    prevention_success = round((flagged_messages / total_messages) * 100, 2)

    cur.close()

    return render_template('dashboard.html',
                           username=session['username'],
                           total_bad_words=total_bad_words,
                           detection_accuracy=detection_accuracy,
                           prevention_success=prevention_success)

# ✅ API for Chart.js
@app.route('/api/stats')
def api_stats():
    cur = mysql.connection.cursor()
    cur.execute("SELECT DATE(created_at), SUM(bad_words) FROM messages GROUP BY DATE(created_at)")
    data = cur.fetchall()
    cur.close()
    labels = [str(row[0]) for row in data]
    values = [row[1] for row in data]
    return jsonify(labels=labels, values=values)

# ✅ Telegram webhook
@app.route('/webhook/telegram', methods=['POST'])
def telegram_webhook():
    data = request.get_json(force=True).get('message', {})
    text = data.get('text', '')
    sender = data.get('from', {}).get('username', 'anon')
    bw = count_bad_words(text)

    cur = mysql.connection.cursor()
    cur.execute("INSERT INTO messages (sender, platform, content, bad_words) VALUES (%s, %s, %s, %s)",
                (sender, 'Telegram', text, bw))
    mysql.connection.commit()
    cur.close()
    return '', 200

# ✅ WhatsApp webhook
@app.route('/webhook/whatsapp', methods=['POST'])
def whatsapp_webhook():
    text = request.form.get('Body', '')
    sender = request.form.get('From', 'anon')
    bw = count_bad_words(text)

    cur = mysql.connection.cursor()
    cur.execute("INSERT INTO messages (sender, platform, content, bad_words) VALUES (%s, %s, %s, %s)",
                (sender, 'WhatsApp', text, bw))
    mysql.connection.commit()
    cur.close()
    return '', 200

# ✅ Run
if __name__ == '__main__':
    app.run(debug=True)


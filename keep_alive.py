from flask import Flask
from threading import Thread

app = Flask(__name__)

@app.route('/')
def home():
    return "ربات Ir_Nova روشن است! ✅"

def run_keep_alive():
    app.run(host='0.0.0.0', port=8080)

def start_keep_alive():
    thread = Thread(target=run_keep_alive)
    thread.daemon = True
    thread.start()
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import json
import numpy as np
from model_trainer import SentimentModel
import plotly
import plotly.express as px
import pandas as pd
import joblib
import os
from datetime import datetime

app = Flask(__name__)

# Configuration for PythonAnywhere
app.config['SECRET_KEY'] = 'your-super-secret-key-change-in-production-12345'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///app.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# User model
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    analyses = db.relationship('AnalysisHistory', backref='author', lazy='dynamic')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

# Analysis history model
class AnalysisHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    text = db.Column(db.Text, nullable=False)
    sentiment = db.Column(db.String(20), nullable=False)
    confidence = db.Column(db.Float, nullable=False)
    timestamp = db.Column(db.DateTime, index=True, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

@login_manager.user_loader
def load_user(id):
    return User.query.get(int(id))

# Initialize the model
model = SentimentModel()
model_path = 'model/sentiment_model.pkl'

# Check if model exists, if not, train and save it
if not os.path.exists(model_path):
    os.makedirs('model', exist_ok=True)
    # Create sample data for demonstration
    sample_data = [
        "This movie is absolutely fantastic! The acting was superb and the plot kept me engaged throughout.",
        "I hated this film. It was boring and the characters were poorly developed.",
        "A decent movie with some good moments but overall nothing special.",
        "The cinematography was stunning, but the story felt lacking in depth.",
        "One of the best movies I've seen this year! Highly recommended.",
        "Poor acting, terrible script, and awful direction. A complete waste of time.",
        "It was okay. Not great but not terrible either.",
        "An amazing masterpiece that deserves all the awards!",
        "I was disappointed with this movie. It didn't live up to the hype.",
        "A solid film with good performances and an interesting storyline.",
        "Absolutely terrible! I want my money back.",
        "A masterpiece of cinema that will be remembered for generations.",
        "Mediocre at best. I've seen better films on TV.",
        "Incredible visuals but the story was weak and predictable.",
        "A heartwarming story with excellent character development.",
        "Boring and predictable. I fell asleep halfway through.",
        "A refreshing take on the genre with unexpected twists.",
        "Overhyped and underwhelming. Don't believe the positive reviews.",
        "A perfect blend of action, drama, and comedy.",
        "Confusing plot with too many unnecessary characters.",
        "Outstanding performances from the entire cast.",
        "The worst movie I've seen in years. Avoid at all costs.",
        "A thought-provoking film that stays with you long after it ends.",
        "Generic and forgettable. Nothing new or original.",
        "A visual spectacle with stunning special effects."
    ]

    sample_labels = [
        'positive', 'negative', 'neutral', 'neutral', 'positive',
        'negative', 'neutral', 'positive', 'negative', 'positive',
        'negative', 'positive', 'neutral', 'neutral', 'positive',
        'negative', 'positive', 'negative', 'positive', 'negative',
        'positive', 'negative', 'positive', 'neutral', 'positive'
    ]
    
    # Train the model
    print("Training model...")
    model.train(sample_data, sample_labels)
    model.save(model_path)
    print("Model trained and saved successfully.")
else:
    # Load the existing model
    print("Loading existing model...")
    model.load(model_path)
    print("Model loaded successfully.")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard'))
        else:
            flash('Invalid username or password', 'error')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if password != confirm_password:
            flash('Passwords do not match', 'error')
        elif User.query.filter_by(username=username).first():
            flash('Username already exists', 'error')
        elif User.query.filter_by(email=email).first():
            flash('Email already exists', 'error')
        else:
            user = User(username=username, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    # Get analysis statistics for the current user
    total_analyses = AnalysisHistory.query.filter_by(user_id=current_user.id).count()
    positive_count = AnalysisHistory.query.filter_by(user_id=current_user.id, sentiment='positive').count()
    negative_count = AnalysisHistory.query.filter_by(user_id=current_user.id, sentiment='negative').count()
    neutral_count = AnalysisHistory.query.filter_by(user_id=current_user.id, sentiment='neutral').count()
    
    return render_template('dashboard.html', 
                         total_analyses=total_analyses,
                         positive_count=positive_count,
                         negative_count=negative_count,
                         neutral_count=neutral_count)

@app.route('/analyze', methods=['POST'])
@login_required
def analyze():
    text = request.form.get('text', '')
    
    if not text:
        return jsonify({'error': 'No text provided'}), 400
    
    try:
        # Predict sentiment
        prediction = model.predict([text])[0]
        probabilities = model.predict_proba([text])[0]
        
        # Create visualization data
        sentiment_data = {
            'sentiment': prediction,
            'confidence': float(max(probabilities)),
            'probabilities': {
                cls: float(prob) for cls, prob in zip(model.classes, probabilities)
            }
        }
        
        # Create a pie chart for probabilities
        prob_df = pd.DataFrame({
            'sentiment': list(sentiment_data['probabilities'].keys()),
            'probability': list(sentiment_data['probabilities'].values())
        })
        
        fig = px.pie(prob_df, values='probability', names='sentiment', 
                     title='Sentiment Probability Distribution',
                     color='sentiment',
                     color_discrete_map={
                         'positive': '#00ff88',
                         'negative': '#ff3860', 
                         'neutral': '#ffdd57'
                     })
        
        graphJSON = json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)
        
        # Save analysis to database
        analysis = AnalysisHistory(
            text=text,
            sentiment=prediction,
            confidence=float(max(probabilities)),
            user_id=current_user.id
        )
        db.session.add(analysis)
        db.session.commit()
        
        return jsonify({
            'sentiment': prediction,
            'confidence': sentiment_data['confidence'],
            'probabilities': sentiment_data['probabilities'],
            'chart': graphJSON
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/batch_analyze', methods=['POST'])
@login_required
def batch_analyze():
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if file and file.filename.endswith('.txt'):
        try:
            texts = file.read().decode('utf-8').splitlines()
            texts = [text.strip() for text in texts if text.strip()]
            
            if not texts:
                return jsonify({'error': 'No valid text in file'}), 400
            
            # Predict sentiments
            predictions = model.predict(texts)
            probabilities = model.predict_proba(texts)
            
            results = []
            for i, text in enumerate(texts):
                results.append({
                    'text': text,
                    'sentiment': predictions[i],
                    'confidence': float(max(probabilities[i])),
                    'probabilities': {
                        cls: float(prob) for cls, prob in zip(model.classes, probabilities[i])
                    }
                })
                
                # Save analysis to database
                analysis = AnalysisHistory(
                    text=text,
                    sentiment=predictions[i],
                    confidence=float(max(probabilities[i])),
                    user_id=current_user.id
                )
                db.session.add(analysis)
            
            db.session.commit()
            
            # Create summary statistics
            sentiment_counts = {
                'positive': sum(1 for r in results if r['sentiment'] == 'positive'),
                'negative': sum(1 for r in results if r['sentiment'] == 'negative'),
                'neutral': sum(1 for r in results if r['sentiment'] == 'neutral')
            }
            
            # Create bar chart for sentiment distribution
            dist_df = pd.DataFrame({
                'sentiment': list(sentiment_counts.keys()),
                'count': list(sentiment_counts.values())
            })
            
            fig = px.bar(dist_df, x='sentiment', y='count', 
                        title='Sentiment Distribution',
                        color='sentiment',
                        color_discrete_map={
                            'positive': '#00ff88',
                            'negative': '#ff3860', 
                            'neutral': '#ffdd57'
                        })
            
            graphJSON = json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)
            
            return jsonify({
                'results': results,
                'summary': sentiment_counts,
                'chart': graphJSON
            })
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    return jsonify({'error': 'Invalid file format. Please upload a TXT file.'}), 400

@app.route('/history')
@login_required
def history():
    page = request.args.get('page', 1, type=int)
    analyses = AnalysisHistory.query.filter_by(user_id=current_user.id).order_by(
        AnalysisHistory.timestamp.desc()).paginate(page=page, per_page=10)
    return render_template('analysis_history.html', analyses=analyses)

# Error handlers
@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=False)
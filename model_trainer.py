import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.naive_bayes import MultinomialNB
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import joblib
from preprocessing import TextPreprocessor

class SentimentModel:
    def __init__(self):
        self.preprocessor = TextPreprocessor()
        self.model = None
        self.classes = None
        
    def train(self, texts, labels):
        # Preprocess the text data
        X = self.preprocessor.fit_transform(texts)
        y = labels
        
        # For small datasets, use a different approach
        if len(texts) < 20:
            # Use a simpler approach for small datasets
            # Train on all data and use cross-validation for evaluation
            
            # Train multiple models and select the best one
            models = {
                'LogisticRegression': LogisticRegression(max_iter=1000),
                'RandomForest': RandomForestClassifier(n_estimators=100),
                'SVM': SVC(kernel='linear', probability=True),
                'NaiveBayes': MultinomialNB()
            }
            
            best_score = 0
            best_model = None
            best_name = ""
            
            for name, model in models.items():
                # Use cross-validation for small datasets
                scores = cross_val_score(model, X, y, cv=min(5, len(texts)))
                score = scores.mean()
                print(f"{name} cross-validation accuracy: {score:.4f}")
                
                if score > best_score:
                    best_score = score
                    best_model = model
                    best_name = name
            
            # Train the best model on all data
            best_model.fit(X, y)
            print(f"Best model: {best_name} with cross-validation accuracy: {best_score:.4f}")
            
            # Set the best model
            self.model = best_model
            self.classes = self.model.classes_
            
            # Evaluate the model
            y_pred = self.model.predict(X)
            print("\nClassification Report on full dataset:")
            print(classification_report(y, y_pred))
            
            return best_score
        else:
            # Use the original approach for larger datasets
            # Split the data
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42, stratify=y
            )
            
            # Train multiple models and select the best one
            models = {
                'LogisticRegression': LogisticRegression(max_iter=1000),
                'RandomForest': RandomForestClassifier(n_estimators=100),
                'SVM': SVC(kernel='linear', probability=True),
                'NaiveBayes': MultinomialNB()
            }
            
            best_score = 0
            best_model = None
            best_name = ""
            
            for name, model in models.items():
                model.fit(X_train, y_train)
                score = model.score(X_test, y_test)
                print(f"{name} accuracy: {score:.4f}")
                
                if score > best_score:
                    best_score = score
                    best_model = model
                    best_name = name
            
            print(f"Best model: {best_name} with accuracy: {best_score:.4f}")
            
            # Set the best model
            self.model = best_model
            self.classes = self.model.classes_
            
            # Evaluate the model
            y_pred = self.model.predict(X_test)
            print("\nClassification Report:")
            print(classification_report(y_test, y_pred))
            
            return best_score
                    
    def predict(self, texts):
        if self.model is None:
            raise Exception("Model not trained yet. Call train() first.")
        
        X = self.preprocessor.transform(texts)
        return self.model.predict(X)
    
    def predict_proba(self, texts):
        if self.model is None:
            raise Exception("Model not trained yet. Call train() first.")
        
        X = self.preprocessor.transform(texts)
        return self.model.predict_proba(X)
    
    def save(self, path):
        joblib.dump({
            'model': self.model,
            'preprocessor': self.preprocessor,
            'classes': self.classes
        }, path)
    
    def load(self, path):
        data = joblib.load(path)
        self.model = data['model']
        self.preprocessor = data['preprocessor']
        self.classes = data['classes']
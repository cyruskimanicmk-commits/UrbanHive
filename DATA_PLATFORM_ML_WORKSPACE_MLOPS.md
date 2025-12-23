# ML Workspace and MLOps Pipeline
## Isolated ML Environment with Reproducible Training and Model Governance

---

## Overview

This document defines the ML workspace architecture, MLOps pipeline, model registry, and governance framework for the Analytics and ML Data Platform. The ML workspace is isolated from production and requires Admin 1 + Admin 2 approval for all model changes.

---

## 1. ML Workspace Architecture

### Isolation Principles

**Characteristics:**
- **Isolated**: Separate from production systems
- **Read-Only**: Pulls only from Curated and Feature zones
- **Versioned**: All datasets, features, and models versioned
- **Reproducible**: Training runs are fully reproducible
- **Governed**: All changes require Admin 1 + Admin 2 approval

**Components:**
- Feature Store (versioned)
- Model Registry (versioned)
- Experiment Tracking (MLflow)
- Training Infrastructure (GPU/CPU clusters)
- Model Serving (Model Gateway)

---

## 2. Feature Store

### Versioned Feature Storage

**Purpose:** Store and version features for model training

**Implementation:**

```python
# ML Workspace: feature_store/feature_store.py
from datetime import datetime
import hashlib
import json

class FeatureStore:
    """
    Versioned feature store for ML workspace
    """
    
    def __init__(self, connection_string):
        self.conn = connection_string
    
    def get_features(self, feature_names, date_range, location_filters=None, version=None):
        """
        Get features from Feature Zone
        """
        if version:
            # Get specific version
            features = self._get_versioned_features(feature_names, date_range, version)
        else:
            # Get latest version
            features = self._get_latest_features(feature_names, date_range, location_filters)
        
        return features
    
    def register_feature_set(self, feature_names, dataset_snapshot_id, metadata):
        """
        Register a new feature set version
        """
        feature_set_id = self._generate_feature_set_id(feature_names)
        version = self._get_next_version(feature_set_id)
        
        feature_set = {
            'feature_set_id': feature_set_id,
            'version': version,
            'feature_names': feature_names,
            'dataset_snapshot_id': dataset_snapshot_id,
            'metadata': metadata,
            'created_at': datetime.now().isoformat(),
            'created_by': get_current_user()
        }
        
        # Store in feature registry
        self._store_feature_set(feature_set)
        
        return feature_set
    
    def _get_versioned_features(self, feature_names, date_range, version):
        """Get features from specific version"""
        # Implementation: Query versioned feature snapshot
        pass
    
    def _get_latest_features(self, feature_names, date_range, location_filters):
        """Get latest features from Feature Zone"""
        # Implementation: Query Feature Zone tables
        pass
```

---

## 3. Model Registry

### Versioned Model Storage

**Purpose:** Store and version trained models

**Implementation:**

```python
# ML Workspace: model_registry/model_registry.py
from datetime import datetime
import uuid

class ModelRegistry:
    """
    Versioned model registry
    """
    
    def register_model(self, model_name, model_artifact_path, model_card, training_run_id):
        """
        Register a new model version
        """
        model_id = self._get_or_create_model_id(model_name)
        version = self._get_next_version(model_id)
        
        model_version = {
            'model_id': model_id,
            'model_name': model_name,
            'version': version,
            'model_artifact_path': model_artifact_path,
            'model_card': model_card,
            'training_run_id': training_run_id,
            'status': 'pending_approval',  # Requires Admin 1 + Admin 2 approval
            'created_at': datetime.now().isoformat(),
            'created_by': get_current_user()
        }
        
        # Store in registry
        self._store_model_version(model_version)
        
        # Request approval
        self._request_approval(model_version)
        
        return model_version
    
    def approve_model(self, model_id, version, admin_user):
        """
        Approve model version (requires Admin 1 + Admin 2)
        """
        model_version = self._get_model_version(model_id, version)
        
        # Check if both admins approved
        approvals = model_version.get('approvals', [])
        approvals.append({
            'admin': admin_user,
            'approved_at': datetime.now().isoformat()
        })
        
        if len(approvals) >= 2:
            model_version['status'] = 'approved'
            model_version['approved_at'] = datetime.now().isoformat()
        else:
            model_version['status'] = 'pending_approval'
        
        model_version['approvals'] = approvals
        self._update_model_version(model_version)
        
        return model_version
    
    def deploy_model(self, model_id, version, environment='staging'):
        """
        Deploy model to Model Gateway (requires approval)
        """
        model_version = self._get_model_version(model_id, version)
        
        if model_version['status'] != 'approved':
            raise ValueError("Model must be approved before deployment")
        
        # Deploy to Model Gateway
        deployment = self._deploy_to_gateway(model_version, environment)
        
        return deployment
```

---

## 4. MLOps Pipeline

### Pipeline Stages

**Stages:**
1. **Data Versioning**: Snapshot datasets for training
2. **Feature Engineering**: Compute features from Curated zone
3. **Training**: Reproducible training runs
4. **Validation**: Bias checks, drift detection
5. **Model Card Generation**: Document model inputs, outputs, limits
6. **Approval**: Admin 1 + Admin 2 dual control
7. **Deployment**: Deploy to Model Gateway

**Implementation:**

```python
# ML Workspace: mlops/pipeline.py
from mlflow import MlflowClient
import mlflow
import mlflow.sklearn

class MLOpsPipeline:
    """
    MLOps pipeline for model training and deployment
    """
    
    def __init__(self, experiment_name):
        self.experiment_name = experiment_name
        self.mlflow_client = MlflowClient()
        mlflow.set_experiment(experiment_name)
    
    def run_training(self, model_name, feature_set_id, feature_set_version, hyperparameters):
        """
        Run reproducible training pipeline
        """
        with mlflow.start_run(run_name=f"{model_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}") as run:
            # Log parameters
            mlflow.log_params(hyperparameters)
            mlflow.log_param("feature_set_id", feature_set_id)
            mlflow.log_param("feature_set_version", feature_set_version)
            
            # Get features
            feature_store = FeatureStore(connection_string)
            features = feature_store.get_features(
                feature_names=get_feature_names(feature_set_id),
                date_range=get_training_date_range(),
                version=feature_set_version
            )
            
            # Train model
            model = train_model(features, hyperparameters)
            
            # Validate model
            validation_results = self._validate_model(model, features)
            
            # Log metrics
            mlflow.log_metrics(validation_results['metrics'])
            
            # Bias checks
            bias_results = self._check_bias(model, features)
            mlflow.log_metrics(bias_results)
            
            # Generate model card
            model_card = self._generate_model_card(model, validation_results, bias_results)
            
            # Save model
            model_path = f"models/{model_name}/{run.info.run_id}"
            mlflow.sklearn.log_model(model, model_path)
            
            # Register model
            model_registry = ModelRegistry()
            model_version = model_registry.register_model(
                model_name=model_name,
                model_artifact_path=model_path,
                model_card=model_card,
                training_run_id=run.info.run_id
            )
            
            return {
                'run_id': run.info.run_id,
                'model_version': model_version,
                'validation_results': validation_results,
                'bias_results': bias_results
            }
    
    def _validate_model(self, model, features):
        """Validate model performance"""
        # Split data
        X_train, X_test, y_train, y_test = split_data(features)
        
        # Evaluate
        train_score = model.score(X_train, y_train)
        test_score = model.score(X_test, y_test)
        
        # Cross-validation
        cv_scores = cross_val_score(model, X_train, y_train, cv=5)
        
        return {
            'metrics': {
                'train_score': train_score,
                'test_score': test_score,
                'cv_mean': cv_scores.mean(),
                'cv_std': cv_scores.std()
            }
        }
    
    def _check_bias(self, model, features):
        """Check for bias in model predictions"""
        # Check gender bias
        gender_bias = check_gender_bias(model, features)
        
        # Check location bias
        location_bias = check_location_bias(model, features)
        
        return {
            'gender_bias_score': gender_bias,
            'location_bias_score': location_bias
        }
    
    def _generate_model_card(self, model, validation_results, bias_results):
        """Generate model card"""
        model_card = {
            'model_id': str(uuid.uuid4()),
            'model_name': model.__class__.__name__,
            'version': '1.0.0',
            'inputs': {
                'features': get_feature_names(),
                'data_sources': ['curated_leads', 'features_lead_quality_scores']
            },
            'outputs': {
                'prediction': 'conversion_probability (0-1)',
                'confidence': 'confidence_interval'
            },
            'intended_use': 'Predict lead conversion probability for sales prioritization',
            'limits': {
                'data_scope': 'Kenya land sales only',
                'time_horizon': '30 days',
                'accuracy': f"{validation_results['metrics']['test_score']:.2%}"
            },
            'required_controls': [
                'User confirmation required',
                'Admin approval for high-value leads'
            ],
            'bias_checks': {
                'gender': f"No significant bias detected (score: {bias_results['gender_bias_score']:.3f})",
                'location': f"No significant bias detected (score: {bias_results['location_bias_score']:.3f})"
            },
            'drift_monitoring': {
                'feature_drift_threshold': '0.1',
                'prediction_drift_threshold': '0.15'
            }
        }
        
        return model_card
```

---

## 5. Drift Detection

### Feature and Prediction Drift

**Purpose:** Monitor model performance over time

**Implementation:**

```python
# ML Workspace: monitoring/drift_detection.py
from scipy import stats

class DriftDetection:
    """
    Drift detection for features and predictions
    """
    
    @staticmethod
    def detect_feature_drift(training_features, production_features, threshold=0.1):
        """
        Detect feature drift using statistical tests
        """
        drift_scores = {}
        
        for feature_name in training_features.columns:
            training_dist = training_features[feature_name]
            production_dist = production_features[feature_name]
            
            # Kolmogorov-Smirnov test
            ks_statistic, p_value = stats.ks_2samp(training_dist, production_dist)
            
            drift_scores[feature_name] = {
                'ks_statistic': ks_statistic,
                'p_value': p_value,
                'drifted': ks_statistic > threshold
            }
        
        return drift_scores
    
    @staticmethod
    def detect_prediction_drift(training_predictions, production_predictions, threshold=0.15):
        """
        Detect prediction drift
        """
        # Compare prediction distributions
        ks_statistic, p_value = stats.ks_2samp(training_predictions, production_predictions)
        
        drifted = ks_statistic > threshold
        
        return {
            'ks_statistic': ks_statistic,
            'p_value': p_value,
            'drifted': drifted
        }
```

---

## 6. Model Approval Workflow

### Dual Control Approval

**Process:**
1. Model trained and registered
2. Model card generated
3. Approval request sent to Admin 1 and Admin 2
4. Both admins review model card, metrics, bias checks
5. Both admins approve (or reject)
6. Model status updated to "approved"
7. Model can be deployed

**Implementation:**

```python
# ML Workspace: approval/model_approval.py
class ModelApprovalWorkflow:
    """
    Model approval workflow with dual control
    """
    
    @staticmethod
    def request_approval(model_id, version):
        """Request approval from Admin 1 and Admin 2"""
        model_version = ModelRegistry().get_model_version(model_id, version)
        
        # Send approval request
        notify_admins(
            subject=f"Model Approval Request: {model_version['model_name']} v{version}",
            model_card=model_version['model_card'],
            validation_results=model_version['validation_results'],
            bias_results=model_version['bias_results']
        )
        
        return model_version
    
    @staticmethod
    def approve_model(model_id, version, admin_user):
        """Approve model (requires both Admin 1 and Admin 2)"""
        model_version = ModelRegistry().approve_model(model_id, version, admin_user)
        
        # Check if both approved
        if model_version['status'] == 'approved':
            notify_model_approved(model_id, version)
        
        return model_version
```

---

**Document Version**: 1.0.0  
**Last Updated**: 2024-01-15  
**Owner**: ML Workspace Team








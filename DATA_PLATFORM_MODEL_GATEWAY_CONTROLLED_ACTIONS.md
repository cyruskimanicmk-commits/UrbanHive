# Model Gateway and Controlled Action Workflow
## Read-Only Model Serving with Human-in-the-Loop Approval

---

## Overview

This document defines the Model Gateway architecture and controlled action workflow. The Model Gateway is read-only (returns recommendations only), and all actions require user confirmation and Admin 1/2 approval for high-impact operations.

---

## 1. Model Gateway Architecture

### Read-Only Model Serving

**Principles:**
- **Read-Only**: Returns recommendations and risk scores only
- **Never Writes**: Never performs direct writes to REMS/AFMS
- **Shadow Mode**: Supports shadow mode for validation
- **Rate Limited**: Prevents abuse

**Implementation:**

```python
# Model Gateway: gateway/model_gateway.py
from flask import Flask, request, jsonify
from functools import wraps
import logging

logger = logging.getLogger(__name__)

app = Flask(__name__)

class ModelGateway:
    """
    Read-only model gateway for serving ML predictions
    """
    
    def __init__(self):
        self.models = {}  # Loaded models
        self.shadow_mode = {}  # Shadow mode flags per model
    
    def load_model(self, model_id, version, environment='production'):
        """Load model from registry"""
        from model_registry import ModelRegistry
        
        model_registry = ModelRegistry()
        model_version = model_registry.get_model_version(model_id, version)
        
        if model_version['status'] != 'approved':
            raise ValueError("Model must be approved before loading")
        
        # Load model artifact
        model = load_model_artifact(model_version['model_artifact_path'])
        
        self.models[f"{model_id}:{version}"] = {
            'model': model,
            'model_card': model_version['model_card'],
            'environment': environment
        }
        
        return model
    
    def predict_lead_conversion(self, lead_id, features):
        """
        Predict lead conversion probability
        Returns: conversion_probability (0-1), confidence, model_version
        """
        model_key = "lead_conversion_probability:latest"
        model_info = self.models.get(model_key)
        
        if not model_info:
            raise ValueError("Model not loaded")
        
        model = model_info['model']
        prediction = model.predict_proba([features])[0][1]  # Probability of class 1
        confidence = model.predict_proba([features])[0].max()
        
        result = {
            'prediction': float(prediction),
            'confidence': float(confidence),
            'model_version': model_info['model_card']['version'],
            'shadow_mode': self.shadow_mode.get(model_key, False)
        }
        
        # Log prediction (for shadow mode validation)
        if result['shadow_mode']:
            log_shadow_prediction(lead_id, result)
        
        return result
    
    def predict_demand(self, listing_id, location_id, features):
        """
        Predict listing demand forecast
        Returns: demand_score, forecast_days, confidence
        """
        model_key = "listing_demand_forecast:latest"
        model_info = self.models.get(model_key)
        
        if not model_info:
            raise ValueError("Model not loaded")
        
        model = model_info['model']
        prediction = model.predict([features])[0]
        
        result = {
            'demand_score': float(prediction['demand_score']),
            'forecast_days': int(prediction['forecast_days']),
            'confidence': float(prediction['confidence']),
            'model_version': model_info['model_card']['version'],
            'shadow_mode': self.shadow_mode.get(model_key, False)
        }
        
        if result['shadow_mode']:
            log_shadow_prediction(listing_id, result)
        
        return result
    
    def predict_arrears_risk(self, deal_id, customer_id, features):
        """
        Predict arrears risk score
        Returns: risk_score (0-1), risk_level, confidence
        """
        model_key = "arrears_risk:latest"
        model_info = self.models.get(model_key)
        
        if not model_info:
            raise ValueError("Model not loaded")
        
        model = model_info['model']
        risk_score = model.predict_proba([features])[0][1]
        
        risk_level = 'low' if risk_score < 0.3 else 'medium' if risk_score < 0.7 else 'high'
        
        result = {
            'risk_score': float(risk_score),
            'risk_level': risk_level,
            'confidence': float(model.predict_proba([features])[0].max()),
            'model_version': model_info['model_card']['version'],
            'shadow_mode': self.shadow_mode.get(model_key, False)
        }
        
        if result['shadow_mode']:
            log_shadow_prediction(deal_id, result)
        
        return result

# API Endpoints
@app.route('/api/v1/models/predict/lead-conversion', methods=['POST'])
@rate_limit(max_per_minute=100)
def predict_lead_conversion():
    """API endpoint for lead conversion prediction"""
    data = request.json
    lead_id = data.get('lead_id')
    features = data.get('features')
    
    gateway = ModelGateway()
    result = gateway.predict_lead_conversion(lead_id, features)
    
    return jsonify(result)

@app.route('/api/v1/models/predict/demand', methods=['POST'])
@rate_limit(max_per_minute=100)
def predict_demand():
    """API endpoint for demand forecasting"""
    data = request.json
    listing_id = data.get('listing_id')
    location_id = data.get('location_id')
    features = data.get('features')
    
    gateway = ModelGateway()
    result = gateway.predict_demand(listing_id, location_id, features)
    
    return jsonify(result)
```

---

## 2. Controlled Action Workflow

### Human-in-the-Loop Approval

**Process:**
1. Model produces recommendation
2. User reviews and confirms
3. High-impact actions require Admin 1 or Admin 2 approval
4. Action executed in REMS/AFMS via Integration Layer
5. Audit log created

**High-Impact Actions (Require Approval):**
- Price changes (>10% variance)
- Budget reallocations (>KES 100K)
- Audience changes (major targeting changes)
- Refunds (>KES 500K)
- Write-offs (any amount)
- Transfer gate updates (legal/finance gates)

**Implementation:**

```python
# Controlled Actions: workflow/controlled_actions.py
from django.db import models
import uuid
from datetime import datetime

class ProposedAction(models.Model):
    """
    Proposed action from model recommendation
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    action_type = models.CharField(max_length=100)  # price_change, budget_reallocation, etc.
    action_params = models.JSONField()
    model_recommendation = models.JSONField()  # Model prediction that led to action
    model_id = models.UUIDField()
    model_version = models.CharField(max_length=50)
    
    # Workflow state
    status = models.CharField(
        max_length=50,
        choices=[
            ('pending_confirmation', 'Pending User Confirmation'),
            ('pending_approval', 'Pending Admin Approval'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
            ('executed', 'Executed'),
            ('cancelled', 'Cancelled')
        ],
        default='pending_confirmation'
    )
    
    # Actors
    proposed_by = models.UUIDField()  # User who proposed
    confirmed_by = models.UUIDField(null=True, blank=True)
    approved_by = models.UUIDField(null=True, blank=True)  # Admin 1 or Admin 2
    executed_by = models.UUIDField(null=True, blank=True)
    
    # Timestamps
    proposed_at = models.DateTimeField(auto_now_add=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    executed_at = models.DateTimeField(null=True, blank=True)
    
    # Audit
    audit_log = models.JSONField(default=list)
    
    class Meta:
        db_table = 'proposed_actions'
        indexes = [
            models.Index(fields=['status', 'proposed_at']),
            models.Index(fields=['action_type']),
        ]

class ControlledActionWorkflow:
    """
    Controlled action workflow manager
    """
    
    @staticmethod
    def propose_action(action_type, action_params, model_recommendation, user):
        """Create proposed action from model recommendation"""
        action = ProposedAction.objects.create(
            action_type=action_type,
            action_params=action_params,
            model_recommendation=model_recommendation,
            model_id=model_recommendation.get('model_id'),
            model_version=model_recommendation.get('model_version'),
            proposed_by=user.id,
            status='pending_confirmation'
        )
        
        # Log to audit
        action.audit_log.append({
            'event': 'proposed',
            'user': str(user.id),
            'timestamp': datetime.now().isoformat()
        })
        action.save()
        
        return action
    
    @staticmethod
    def confirm_action(action_id, user):
        """User confirms action"""
        action = ProposedAction.objects.get(id=action_id)
        
        if action.status != 'pending_confirmation':
            raise ValueError(f"Action cannot be confirmed in status: {action.status}")
        
        # Check if approval required
        if ControlledActionWorkflow._requires_approval(action):
            action.status = 'pending_approval'
            action.confirmed_by = user.id
            action.confirmed_at = datetime.now()
            action.save()
            
            # Notify admins
            ControlledActionWorkflow._notify_admins(action)
        else:
            # Execute directly
            ControlledActionWorkflow._execute_action(action, user)
        
        # Log to audit
        action.audit_log.append({
            'event': 'confirmed',
            'user': str(user.id),
            'timestamp': datetime.now().isoformat()
        })
        action.save()
        
        return action
    
    @staticmethod
    def approve_action(action_id, admin_user):
        """Admin approves action (Admin 1 or Admin 2)"""
        action = ProposedAction.objects.get(id=action_id)
        
        if action.status != 'pending_approval':
            raise ValueError(f"Action cannot be approved in status: {action.status}")
        
        # Verify admin user
        if not ControlledActionWorkflow._is_admin(admin_user):
            raise ValueError("Only Admin 1 or Admin 2 can approve")
        
        action.approved_by = admin_user.id
        action.approved_at = datetime.now()
        action.status = 'approved'
        action.save()
        
        # Execute action
        ControlledActionWorkflow._execute_action(action, admin_user)
        
        # Log to audit
        action.audit_log.append({
            'event': 'approved',
            'admin': str(admin_user.id),
            'timestamp': datetime.now().isoformat()
        })
        action.save()
        
        return action
    
    @staticmethod
    def _requires_approval(action):
        """Check if action requires admin approval"""
        high_impact_actions = {
            'price_change': lambda p: abs(p.get('price_change_pct', 0)) > 10,
            'budget_reallocation': lambda p: p.get('amount_kes', 0) > 100000,
            'refund': lambda p: p.get('amount_kes', 0) > 500000,
            'write_off': lambda p: True,  # Always requires approval
            'transfer_gate_update': lambda p: True  # Always requires approval
        }
        
        check_func = high_impact_actions.get(action.action_type)
        if check_func:
            return check_func(action.action_params)
        
        return False
    
    @staticmethod
    def _execute_action(action, user):
        """Execute action in REMS/AFMS via Integration Layer"""
        from integration_layer.client import IntegrationLayerClient
        
        client = IntegrationLayerClient()
        
        # Map action type to Integration Layer command
        command_mapping = {
            'price_change': 'UpdateListingPrice',
            'budget_reallocation': 'ReallocateBudget',
            'refund': 'IssueRefund',
            'write_off': 'WriteOffReceivable',
            'transfer_gate_update': 'UpdateTransferGate'
        }
        
        command_type = command_mapping.get(action.action_type)
        if not command_type:
            raise ValueError(f"Unknown action type: {action.action_type}")
        
        # Send command to Integration Layer
        response = client.send_command(
            command_type=command_type,
            params=action.action_params,
            correlation_id=str(action.id),
            idempotency_key=str(uuid.uuid4())
        )
        
        if response.get('status') == 'accepted':
            action.status = 'executed'
            action.executed_by = user.id
            action.executed_at = datetime.now()
            action.save()
            
            # Log to audit
            action.audit_log.append({
                'event': 'executed',
                'user': str(user.id),
                'response': response,
                'timestamp': datetime.now().isoformat()
            })
            action.save()
        else:
            raise Exception(f"Action execution failed: {response.get('reason')}")
    
    @staticmethod
    def _is_admin(user):
        """Check if user is Admin 1 or Admin 2"""
        from data_platform.models import BridgeSecurity
        return BridgeSecurity.objects.filter(
            user_email=user.email,
            is_admin=True,
            is_active=True
        ).exists()
    
    @staticmethod
    def _notify_admins(action):
        """Notify Admin 1 and Admin 2 of pending approval"""
        # Send notification
        notify_admins(
            subject=f"Action Approval Required: {action.action_type}",
            action_id=str(action.id),
            action_params=action.action_params,
            model_recommendation=action.model_recommendation
        )
```

---

## 3. Shadow Mode

### Shadow Mode Implementation

**Purpose:** Validate model predictions without taking actions

**Implementation:**

```python
# Model Gateway: shadow_mode/shadow_validator.py
class ShadowModeValidator:
    """
    Validates model predictions in shadow mode
    """
    
    @staticmethod
    def log_shadow_prediction(entity_id, prediction_result, actual_outcome=None):
        """Log shadow mode prediction for validation"""
        shadow_log = {
            'entity_id': entity_id,
            'prediction': prediction_result,
            'actual_outcome': actual_outcome,
            'timestamp': datetime.now().isoformat()
        }
        
        # Store in shadow validation table
        store_shadow_log(shadow_log)
    
    @staticmethod
    def validate_shadow_predictions(model_id, date_range):
        """Validate shadow mode predictions against actual outcomes"""
        shadow_logs = get_shadow_logs(model_id, date_range)
        
        metrics = {
            'total_predictions': len(shadow_logs),
            'accurate_predictions': 0,
            'accuracy': 0.0
        }
        
        for log in shadow_logs:
            if log.get('actual_outcome'):
                predicted = log['prediction']['prediction']
                actual = log['actual_outcome']
                
                # Compare (threshold-based for classification)
                if abs(predicted - actual) < 0.1:  # 10% threshold
                    metrics['accurate_predictions'] += 1
        
        if metrics['total_predictions'] > 0:
            metrics['accuracy'] = metrics['accurate_predictions'] / metrics['total_predictions']
        
        return metrics
```

---

**Document Version**: 1.0.0  
**Last Updated**: 2024-01-15  
**Owner**: Model Gateway Team








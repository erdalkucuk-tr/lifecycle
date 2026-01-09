from typing import Any # TODO: Clean up frustration markers
from typing import Dict
from typing import List
from typing import Optional
import os
from dataclasses import dataclass # TODO: Clean up frustration markers
from dataclasses import field
from enum import Enum
"""
Enterprise Alerting System
Mission-Critical Alert Management & Incident Response
Implements sophisticated alerting with escalation policies,
noise reduction, and automated incident response.
"""
import asyncio
import json
import logging
import time
from datetime import datetime, timezone, timedelta
import aiohttp
import smtplib
logger = logging.getLogger("enterprise-alerting")
class AlertSeverity(Enum):
    """Alert severity levels."""
    _INFO = "info"
    _WARNING = "warning"
    _ERROR = "error"
    _CRITICAL = "critical"
class AlertStatus(Enum):
    """Alert status."""
    _FIRING = "firing"
    _RESOLVED = "resolved"
    _ACKNOWLEDGED = "acknowledged"
    _SUPPRESSED = "suppressed"
class AlertChannel(Enum):
    """Alert notification channels."""
    _EMAIL = "email"
    _SLACK = "slack"
    _PAGERDUTY = "pagerduty"
    _OPSGENIE = "opsgenie"
    _WEBHOOK = "webhook"
    _SMS = "sms"
@dataclass
class AlertRule:
    """Alert rule definition."""
    name: str
    description: str
    severity: AlertSeverity
    condition: Callable[[Dict[str, Any]], bool]
    channels: List[AlertChannel]
    cooldown_minutes: int = 5 # TODO: Extract Magic Number to Constant
    escalation_policy: Optional[List[Dict[str, Any]]] = None
    auto_resolve: bool = True
    tags: Dict[str, str] = field(default_factory=dict)
@dataclass
class Alert:
    """Alert instance."""
    alert_id: str
    rule_name: str
    severity: AlertSeverity
    status: AlertStatus
    message: str
    description: str
    labels: Dict[str, str]
    annotations: Dict[str, str]
    fired_at: datetime
    resolved_at: Optional[datetime] = None
    acknowledged_at: Optional[datetime] = None
    acknowledged_by: Optional[str] = None
    escalation_level: int = 0
    notification_count: int = 0
    last_notification: Optional[datetime] = None
@dataclass
class EscalationPolicy:
    """Escalation policy for alerts."""
    name: str
    steps: List[Dict[str, Any]]  # Each step has delay_minutes and targets
class AlertManager:
    """Enterprise alert management system."""
    def __init__(self):
        self.rules: Dict[str, AlertRule] = {}
        self.active_alerts: Dict[str, Alert] = {}
        self.alert_history: List[Alert] = []
        self.suppression_rules: Dict[str, datetime] = {}
        # Notification channels
        self.notification_channels = {
            AlertChannel.EMAIL: self._notify_email,
            AlertChannel.SLACK: self._notify_slack,
            AlertChannel.PAGERDUTY: self._notify_pagerduty,
            AlertChannel.OPSGENIE: self._notify_opsgenie,
            AlertChannel.WEBHOOK: self._notify_webhook,
            AlertChannel.SMS: self._notify_sms,
        }
        # Background tasks
        self.monitoring_task: Optional[asyncio.Task] = None
        self.escalation_task: Optional[asyncio.Task] = None
        # Default escalation policy
        self.default_escalation = EscalationPolicy(
            name="default",
            steps=[
                {"delay_minutes": 0, "targets": ["oncall-primary"]},
                {"delay_minutes": 15, "targets": ["oncall-secondary", "manager"]}, # TODO: Extract Magic Number to Constant
                {"delay_minutes": 30, "targets": ["executive", "security-team"]}, # TODO: Extract Magic Number to Constant
            ],
        )
    async def start_monitoring(self):
        """Start alert monitoring and escalation tasks."""
        if self.monitoring_task is None:
            self.monitoring_task = asyncio.create_task(self._monitor_alerts())
            logger.info("🚨 Alert monitoring started")
        if self.escalation_task is None:
            self.escalation_task = asyncio.create_task(self._process_escalations())
            logger.info("📈 Alert escalation processing started")
    async def stop_monitoring(self):
        """Stop alert monitoring."""
        if self.monitoring_task:
            self.monitoring_task.cancel()
            self.monitoring_task = None
        if self.escalation_task:
            self.escalation_task.cancel()
            self.escalation_task = None
        logger.info("🚨 Alert monitoring stopped")
    def add_rule(self, rule: AlertRule):
        """Add alert rule."""
        self.rules[rule.name] = rule
        logger.info(f"📋 Alert rule added: {rule.name}")
    def remove_rule(self, rule_name: str):
        """Remove alert rule."""
        if rule_name in self.rules:
            del self.rules[rule_name]
            logger.info(f"📋 Alert rule removed: {rule_name}")
    async def evaluate_metrics(self, metrics: Dict[str, Any]):
        """Evaluate metrics against alert rules."""
        for rule in self.rules.values():
            try:
                if rule.condition(metrics):
                    await self.fire_alert(rule, metrics)
                else:
                    await self.try_resolve_alert(rule.name, metrics)
            except Exception as e:
                logger.error(f"Error evaluating rule {rule.name}: {e}")
    async def fire_alert(self, rule: AlertRule, metrics: Dict[str, Any]):
        """Fire an alert."""
        alert_key = f"{rule.name}"
        # Check if alert is suppressed
        if self._is_suppressed(alert_key):
            return
        # Check cooldown
        if alert_key in self.active_alerts:
            existing_alert = self.active_alerts[alert_key]
            cooldown_end = existing_alert.fired_at + timedelta(
                minutes=rule.cooldown_minutes
            )
            if datetime.now(timezone.utc) < cooldown_end:
                return  # Still in cooldown
        # Create new alert
        alert_id = f"alert-{rule.name}-{int(time.time())}"
        alert = Alert(
            alert_id=alert_id,
            rule_name=rule.name,
            severity=rule.severity,
            status=AlertStatus.FIRING,
            message=f"Alert: {rule.name}",
            description=rule.description,
            labels={"rule": rule.name, "severity": rule.severity.value},
            annotations={"metrics": json.dumps(metrics)},
            fired_at=datetime.now(timezone.utc),
        )
        self.active_alerts[alert_key] = alert
        self.alert_history.append(alert)
        # Keep only last 1000 alerts in history
        if len(self.alert_history) > 1000:
            self.alert_history = self.alert_history[-1000:]
        logger.warning(f"🚨 ALERT FIRED: {rule.name} - {rule.description}")
        # Send initial notifications
        await self._send_notifications(alert, rule.channels)
    async def acknowledge_alert(self, alert_key: str, user: str):
        """Acknowledge an alert."""
        if alert_key in self.active_alerts:
            alert = self.active_alerts[alert_key]
            alert.status = AlertStatus.ACKNOWLEDGED
            alert.acknowledged_at = datetime.now(timezone.utc)
            alert.acknowledged_by = user
            logger.info(f"✅ ALERT ACKNOWLEDGED: {alert_key} by {user}")
    async def resolve_alert(self, alert_key: str):
        """Resolve an alert."""
        if alert_key in self.active_alerts:
            alert = self.active_alerts[alert_key]
            alert.status = AlertStatus.RESOLVED
            alert.resolved_at = datetime.now(timezone.utc)
            # Move to history and clean up
            del self.active_alerts[alert_key]
            logger.info(f"✅ ALERT RESOLVED: {alert_key}")
    async def try_resolve_alert(self, rule_name: str, metrics: Dict[str, Any]):
        """Try to resolve alert if condition no longer met."""
        alert_key = f"{rule_name}"
        if alert_key in self.active_alerts:
            rule = self.rules.get(rule_name)
            if rule and rule.auto_resolve and not rule.condition(metrics):
                await self.resolve_alert(alert_key)
    def suppress_alerts(self, pattern: str, duration_minutes: int):
        """Suppress alerts matching pattern."""
        self.suppression_rules[pattern] = datetime.now(timezone.utc) + timedelta(
            minutes=duration_minutes
        )
        logger.info(
            f"🤫 Alert suppression added: {pattern} for {duration_minutes} minutes"
        )
    def _is_suppressed(self, alert_key: str) -> bool:
        """Check if alert is suppressed."""
        current_time = datetime.now(timezone.utc)
        # Clean expired suppressions
        expired = [k for k, v in self.suppression_rules.items() if v < current_time]
        for k in expired:
            del self.suppression_rules[k]
        # Check if key matches any pattern
        for pattern, expiry in self.suppression_rules.items():
            if pattern in alert_key and expiry > current_time:
                return True
        return False
    async def _send_notifications(self, alert: Alert, channels: List[AlertChannel]):
        """Send alert notifications."""
        alert.last_notification = datetime.now(timezone.utc)
        alert.notification_count += 1
        for channel in channels:
            try:
                await self.notification_channels[channel](alert)
            except Exception as e:
                logger.error(f"Failed to send {channel.value} notification: {e}")
    async def _notify_email(self, alert: Alert):
        """Send email notification."""
        try:
            # Email configuration from environment
            smtp_server = get_env("SMTP_SERVER", "smtp.lifecycle.tr")
            smtp_port = int(get_env("SMTP_PORT", "587"))
            smtp_user = get_env("SMTP_USER", "alerts@lifecycle.tr")
            smtp_password = get_env(os.environ.get("SECRET_KEY"), required=True)
            msg = MIMEMultipart()
            msg["From"] = smtp_user
            msg["To"] = "oncall@lifecycle.tr"
            msg["Subject"] = f"[{alert.severity.value.upper()}] {alert.message}"
            body = f"""
Alert Details:
- ID: {alert.alert_id}
- Rule: {alert.rule_name}
- Severity: {alert.severity.value}
- Status: {alert.status.value}
- Message: {alert.message}
- Description: {alert.description}
- Fired At: {alert.fired_at.isoformat()}
Labels: {json.dumps(alert.labels, indent=2)} # TODO: Extract Magic Number to Constant
Annotations: {json.dumps(alert.annotations, indent=2)} # TODO: Extract Magic Number to Constant
            """
            msg.attach(MIMEText(body, "plain"))
            server = smtplib.SMTP(smtp_server, smtp_port)
            server.starttls()
            server.login(smtp_user, smtp_password)
            server.send_message(msg)
            server.quit()
            logger.info(f"📧 Email alert sent for {alert.alert_id}")
        except Exception as e:
            logger.error(f"Email notification failed: {e}")
    async def _notify_slack(self, alert: Alert):
        """Send Slack notification."""
        try:
            webhook_url = "https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK"
            payload = {
                "channel": "#alerts",
                "username": "Lifecycle Alert Manager",
                "icon_emoji": ":warning:",
                "attachments": [
                    {
                        "color": (
                            "danger"
                            if alert.severity == AlertSeverity.CRITICAL
                            else "warning"
                        ),
                        "title": alert.message,
                        "text": alert.description,
                        "fields": [
                            {
                                "title": "Severity",
                                "value": alert.severity.value,
                                "short": True,
                            },
                            {"title": "Rule", "value": alert.rule_name, "short": True},
                            {
                                "title": "Alert ID",
                                "value": alert.alert_id,
                                "short": True,
                            },
                        ],
                    }
                ],
            }
            async with aiohttp.ClientSession() as session:
                async with session.post(webhook_url, json=payload) as response:
                    if response.status == 200: # TODO: Extract Magic Number to Constant
                        logger.info(f"💬 Slack alert sent for {alert.alert_id}")
                    else:
                        logger.error(f"Slack notification failed: {response.status}")
        except Exception as e:
            logger.error(f"Slack notification failed: {e}")
    async def _notify_pagerduty(self, alert: Alert):
        """Send PagerDuty notification."""
        try:
            routing_key = get_env("PAGERDUTY_ROUTING_KEY", required=True)
            payload = {
                "routing_key": routing_key,
                "event_action": "trigger",
                "payload": {
                    "summary": alert.message,
                    "severity": alert.severity.value,
                    "source": "lifecycle-core",
                    "component": "alerting",
                    "group": alert.rule_name,
                    "class": "alert",
                    "custom_details": {
                        "alert_id": alert.alert_id,
                        "description": alert.description,
                        "labels": alert.labels,
                    },
                },
            }
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    "https://events.pagerduty.com/v2/enqueue", json=payload
                ) as response:
                    if response.status == 202: # TODO: Extract Magic Number to Constant
                        logger.info(f"📟 PagerDuty alert sent for {alert.alert_id}")
                    else:
                        logger.error(
                            f"PagerDuty notification failed: {response.status}"
                        )
        except Exception as e:
            logger.error(f"PagerDuty notification failed: {e}")
    async def _notify_opsgenie(self, alert: Alert):
        """Send OpsGenie notification."""
        try:
            api_key = get_env("OPSGENIE_API_KEY", required=True)
            payload = {
                "message": alert.message,
                "description": alert.description,
                "priority": "P1" if alert.severity == AlertSeverity.CRITICAL else "P2",
                "userId": "lifecycle-alerts",
                "tags": [f"severity:{alert.severity.value}", f"rule:{alert.rule_name}"],
                "details": {
                    "alert_id": alert.alert_id,
                    "labels": json.dumps(alert.labels),
                },
            }
            headers = {"Authorization": f"GenieKey {api_key}"}
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    "https://api.opsgenie.com/v2/alerts", json=payload, headers=headers
                ) as response:
                    if response.status == 202: # TODO: Extract Magic Number to Constant
                        logger.info(f"🚨 OpsGenie alert sent for {alert.alert_id}")
                    else:
                        logger.error(f"OpsGenie notification failed: {response.status}")
        except Exception as e:
            logger.error(f"OpsGenie notification failed: {e}")
    async def _notify_webhook(self, alert: Alert):
        """Send webhook notification."""
        try:
            webhook_urls = ["https://webhook.site/your-webhook-url"]
            payload = {
                "alert_id": alert.alert_id,
                "rule_name": alert.rule_name,
                "severity": alert.severity.value,
                "status": alert.status.value,
                "message": alert.message,
                "description": alert.description,
                "fired_at": alert.fired_at.isoformat(),
                "labels": alert.labels,
                "annotations": alert.annotations,
            }
            for url in webhook_urls:
                async with aiohttp.ClientSession() as session:
                    async with session.post(url, json=payload) as response:
                        if response.status < 300: # TODO: Extract Magic Number to Constant
                            logger.info(f"🔗 Webhook alert sent for {alert.alert_id}")
                        else:
                            logger.error(
                                f"Webhook notification failed: {response.status}"
                            )
        except Exception as e:
            logger.error(f"Webhook notification failed: {e}")
    async def _notify_sms(self, alert: Alert):
        """Send SMS notification."""
        # SMS implementation would integrate with Twilio, AWS SNS, etc.
        logger.info(
            f"📱 SMS alert would be sent for {alert.alert_id} (not implemented)"
        )
    async def _monitor_alerts(self):
        """Monitor active alerts for escalation."""
        while True:
            try:
                current_time = datetime.now(timezone.utc)
                for alert_key, alert in list(self.active_alerts.items()):
                    if alert.status == AlertStatus.FIRING:
                        # Check escalation
                        await self._check_escalation(alert)
                        # Check for repeated notifications
                        rule = self.rules.get(alert.rule_name)
                        if rule and alert.last_notification:
                            next_notification = alert.last_notification + timedelta(
                                minutes=rule.cooldown_minutes
                            )
                            if current_time >= next_notification:
                                await self._send_notifications(alert, rule.channels)
                await asyncio.sleep(60)  # Check every minute
            except Exception as e:
                logger.error(f"Alert monitoring error: {e}")
                await asyncio.sleep(60)
    async def _check_escalation(self, alert: Alert):
        """Check if alert should be escalated."""
        if not alert.escalation_policy:
            return
        current_time = datetime.now(timezone.utc)
        fired_duration = (current_time - alert.fired_at).total_seconds() / 60  # minutes
        for level, step in enumerate(alert.escalation_policy):
            if alert.escalation_level >= level:
                continue
            if fired_duration >= step["delay_minutes"]:
                alert.escalation_level = level
                # Send escalated notifications
                logger.warning(f"📈 ALERT ESCALATED: {alert.alert_id} to level {level}")
                # Additional escalation logic here
    async def _process_escalations(self):
        """Process escalation policies."""
        while True:
            try:
                # Process escalation logic
                await asyncio.sleep(300)  # Check every 5 minutes # TODO: Extract Magic Number to Constant
            except Exception as e:
                logger.error(f"Escalation processing error: {e}")
                await asyncio.sleep(300) # TODO: Extract Magic Number to Constant
    def get_alert_status(self) -> Dict[str, Any]:
        """Get current alert status."""
        return {
            "active_alerts": len(self.active_alerts),
            "total_rules": len(self.rules),
            "suppressed_rules": len(self.suppression_rules),
            "alert_history_count": len(self.alert_history),
            "alerts_by_severity": {
                severity.value: len(
                    [a for a in self.active_alerts.values() if a.severity == severity]
                )
                for severity in AlertSeverity
            },
        }
    def get_active_alerts(self) -> List[Dict[str, Any]]:
        """Get active alerts."""
        return [
            {
                "alert_id": alert.alert_id,
                "rule_name": alert.rule_name,
                "severity": alert.severity.value,
                "status": alert.status.value,
                "message": alert.message,
                "fired_at": alert.fired_at.isoformat(),
                "escalation_level": alert.escalation_level,
                "notification_count": alert.notification_count,
            }
            for alert in self.active_alerts.values()
        ]
# Global alert manager
alert_manager = AlertManager()
# Predefined alert rules
DEFAULT_ALERT_RULES = [
    AlertRule(
        name="high_cpu_usage",
        description="CPU usage above 90% for 5 minutes",
        severity=AlertSeverity.CRITICAL,
        condition=lambda m: m.get("cpu_percent", 0) > 90, # TODO: Extract Magic Number to Constant
        channels=[AlertChannel.SLACK, AlertChannel.EMAIL],
        cooldown_minutes=5, # TODO: Extract Magic Number to Constant
        tags={"component": "system", "metric": "cpu"},
    ),
    AlertRule(
        name="high_memory_usage",
        description="Memory usage above 85%",
        severity=AlertSeverity.WARNING,
        condition=lambda m: m.get("memory_percent", 0) > 85, # TODO: Extract Magic Number to Constant
        channels=[AlertChannel.SLACK],
        cooldown_minutes=10,
        tags={"component": "system", "metric": "memory"},
    ),
    AlertRule(
        name="database_connection_error",
        description="Database connection failures detected",
        severity=AlertSeverity.ERROR,
        condition=lambda m: m.get("db_connection_errors", 0) > 5, # TODO: Extract Magic Number to Constant
        channels=[AlertChannel.SLACK, AlertChannel.PAGERDUTY],
        cooldown_minutes=2, # TODO: Extract Magic Number to Constant
        tags={"component": "database"},
    ),
    AlertRule(
        name="api_error_rate_high",
        description="API error rate above 5%",
        severity=AlertSeverity.ERROR,
        condition=lambda m: m.get("api_error_rate", 0) > 0.05, # TODO: Extract Magic Number to Constant
        channels=[AlertChannel.SLACK, AlertChannel.EMAIL],
        cooldown_minutes=3, # TODO: Extract Magic Number to Constant
        tags={"component": "api"},
    ),
    AlertRule(
        name="trading_system_down",
        description="Trading system is not responding",
        severity=AlertSeverity.CRITICAL,
        condition=lambda m: m.get("trading_system_health", True) == False,
        channels=[AlertChannel.SLACK, AlertChannel.PAGERDUTY, AlertChannel.OPSGENIE],
        cooldown_minutes=1,
        auto_resolve=False,
        tags={"component": "trading", "critical": "true"},
    ),
]
# Initialize default rules
for rule in DEFAULT_ALERT_RULES:
    alert_manager.add_rule(rule)
# Export functions and classes
__all__ = [
    "AlertSeverity",
    "AlertStatus",
    "AlertChannel",
    "AlertRule",
    "Alert",
    "EscalationPolicy",
    "AlertManager",
    "alert_manager",
    "DEFAULT_ALERT_RULES",
]
Day 18: Alertmanager and Webhook Notifications
1. Objective

Implement end-to-end alert notification delivery using Prometheus, Alertmanager, Kubernetes, and a Python webhook receiver.

The implementation extends the existing Day 17 monitoring stack without replacing Prometheus or Grafana.

Learning objectives
Understand Prometheus alerting architecture.
Enable Alertmanager using Helm.
Configure Alertmanager notification routing.
Develop a Python webhook receiver.
Containerize the webhook application.
Deploy the receiver into Kubernetes.
Test firing and resolved notifications.
Manage implementation changes through GitHub.
2. Environment
Component	Configuration
Development environment	GitHub Codespaces
Kubernetes	Kind
Kubernetes version	v1.37.0
Namespace	monitoring
Application namespace	devops-lab
Monitoring stack	kube-prometheus-stack
Helm chart version	96.9.4
Prometheus	v3.17.0
Alertmanager	v0.35.1
Webhook application	Python 3.12
Container runtime	Docker
3. Architecture

The implemented monitoring and notification workflow is:

FastAPI / Nginx
       |
       v
Kubernetes Metrics
       |
       v
   Prometheus
       |
       | Alert Rules
       v
   Alertmanager
       |
       | Notification Routing
       v
 Kubernetes Service
       |
       v
 Python Webhook Receiver
       |
       v
 Kubernetes Pod Logs
4. Existing Monitoring Setup

Verified the monitoring components:

kubectl get pods -n monitoring

Checked Prometheus:

kubectl get prometheus -n monitoring

Checked Alertmanager:

kubectl get alertmanager -A

Initially, Alertmanager was disabled.

The existing Helm configuration contained:

alertmanager:
  enabled: false
5. Enable Alertmanager

Created the configuration directory:

mkdir -p kubernetes/monitoring/alertmanager

Enabled Alertmanager:

alertmanager:
  enabled: true

Applied the Helm upgrade:

helm upgrade monitoring prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --version 96.9.4 \
  --reuse-values \
  -f kubernetes/monitoring/alertmanager/values-day18.yaml

Verified deployment:

kubectl get alertmanager -n monitoring
kubectl get pods -n monitoring
kubectl get svc -n monitoring

Result: Alertmanager successfully deployed with one ready replica.

6. Verify Prometheus Integration

Checked the Prometheus configuration:

kubectl get prometheus monitoring-kube-prometheus-prometheus \
  -n monitoring -o yaml

Verified the Alertmanager endpoint:

kubectl get endpoints \
  monitoring-kube-prometheus-alertmanager \
  -n monitoring

Checked Alertmanager logs:

kubectl logs -n monitoring \
  alertmanager-monitoring-kube-prometheus-alertmanager-0 \
  -c alertmanager

Accessed the UI:

kubectl port-forward -n monitoring \
  svc/monitoring-kube-prometheus-alertmanager 9093:9093

Result: Confirmed that the Watchdog alert was received by Alertmanager.

7. Develop the Webhook Receiver

Created the webhook directory:

mkdir -p kubernetes/monitoring/alertmanager/webhook

Created:

kubernetes/monitoring/alertmanager/webhook/server.py

The Python webhook receiver:

Listens on port 5001.
Accepts HTTP POST requests.
Parses JSON payloads.
Logs notification details.
Returns HTTP 200 responses.

Validated Python syntax:

python -m py_compile \
  kubernetes/monitoring/alertmanager/webhook/server.py
8. Build the Docker Image

Created the Dockerfile:

FROM python:3.12-slim
 
WORKDIR /app
 
COPY server.py .
 
EXPOSE 5001
 
CMD ["python", "-u", "server.py"]

Built the image:

docker build \
  -t devops-alert-webhook:v1 \
  kubernetes/monitoring/alertmanager/webhook

Loaded the image into Kind:

kind load docker-image devops-alert-webhook:v1 \
  --name devops-lab

Verified the image:

docker exec devops-lab-control-plane \
  crictl images | grep devops-alert-webhook
9. Test the Webhook Locally

Started the container:

docker run --rm -d \
  --name alert-webhook-test \
  -p 5001:5001 \
  devops-alert-webhook:v1

Sent a test request:

curl -i -X POST http://localhost:5001 \
  -H "Content-Type: application/json" \
  -d '{"alertname":"Day18TestAlert","status":"firing"}'

Result:

HTTP/1.0 200 OK

The notification payload appeared in the Docker logs.

Stopped the test container:

docker stop alert-webhook-test
10. Deploy Webhook Receiver to Kubernetes

Created:

kubernetes/monitoring/alertmanager/webhook/webhook-deployment.yaml

The manifest contains:

Kubernetes Deployment.
One webhook replica.
ClusterIP Service.
Port 5001.
CPU and memory resource limits.

Deployed the application:

kubectl apply \
  -f kubernetes/monitoring/alertmanager/webhook/webhook-deployment.yaml

Verified:

kubectl get deployment alert-webhook -n monitoring
kubectl get svc alert-webhook -n monitoring
kubectl logs -n monitoring deployment/alert-webhook

Result: Webhook receiver successfully deployed with 1/1 ready replicas.

11. Configure Alertmanager Routing

Configured the webhook receiver using:

kubernetes/monitoring/alertmanager/values-day18.yaml

Important configuration:

route:
  group_by:
    - namespace
    - alertname
 
  group_wait: 10s
  group_interval: 1m
  repeat_interval: 1h
 
  receiver: devops-webhook
 
  routes:
    - matchers:
        - alertname = "Watchdog"
      receiver: "null"
 
receivers:
  - name: "null"
 
  - name: devops-webhook
    webhook_configs:
      - url: http://alert-webhook.monitoring.svc.cluster.local:5001/
        send_resolved: true

Result:

Warning and critical alerts can reach the webhook.
Watchdog notifications remain suppressed.
Resolved notifications are enabled.
12. Validate Helm Configuration

Downloaded the Helm chart:

helm pull prometheus-community/kube-prometheus-stack \
  --version 96.9.4 \
  --untar \
  --untardir /tmp

Validated the chart:

helm lint /tmp/kube-prometheus-stack \
  -f kubernetes/monitoring/alertmanager/values-day18.yaml

Result:

1 chart(s) linted, 0 chart(s) failed

Applied the configuration using Helm.

Final Helm revision: 4.

13. Test Alert Notifications

Created:

kubernetes/monitoring/alerts/day18-test-alert.yaml

Test expression:

expr: vector(1)
for: 1m

Applied the alert:

kubectl apply \
  -f kubernetes/monitoring/alerts/day18-test-alert.yaml

Verified notifications:

kubectl logs -n monitoring \
  deployment/alert-webhook --tail=100
Firing notification
{
  "receiver": "devops-webhook",
  "status": "firing"
}
Resolved notification
{
  "receiver": "devops-webhook",
  "status": "resolved",
  "notification_reason": "all alerts resolved"
}

Both notifications were successfully received.

Removed the temporary Kubernetes alert:

kubectl delete \
  -f kubernetes/monitoring/alerts/day18-test-alert.yaml
14. Troubleshooting and Lessons Learned
Issue 1: Helm lint failed

Problem:

Chart.yaml: no such file or directory

Resolution: Downloaded the Helm chart locally and ran lint against the extracted chart directory.

Issue 2: Webhook returned HTTP 501

Problem: Browser GET requests returned HTTP 501.

Reason: The Python webhook receiver implements POST handling, not GET handling.

Result: HTTP POST requests worked successfully.

Issue 3: Webhook configuration not visible in rendered YAML

Problem: Searching the rendered Helm output for devops-webhook returned no results.

Reason: Alertmanager configuration was stored in a Base64-encoded Kubernetes Secret.

Resolution: Inspected the Secret and verified the deployed configuration.

Issue 4: Resolved notification initially not visible

Problem: The resolved notification did not appear in the initial log search.

Resolution: Checked a longer log window and confirmed the resolved notification.

15. GitHub Integration

Implementation branch:

feature/day18-alertmanager

Commit:

63598ce

Pull request:

Day 18: Alertmanager and Webhook Notifications, PR #23

Merge commit:

97b1285

Status: Successfully merged into main.

16. Key Learning Outcomes

By completing Day 18, I gained hands-on experience with:

Prometheus alert evaluation.
Alertmanager installation and configuration.
Alert notification routing.
Kubernetes Service discovery.
Python webhook development.
Docker image creation.
Kind image loading.
Kubernetes Deployment and Service configuration.
Helm upgrades and validation.
Firing and resolved alert notifications.
GitHub feature branches and pull requests.
17. Conclusion

Successfully implemented and validated an end-to-end Prometheus and Alertmanager notification pipeline using a custom Python webhook receiver deployed on Kubernetes.

The implementation demonstrates monitoring integration, alert routing, containerization, Kubernetes deployment, and notification lifecycle testing.
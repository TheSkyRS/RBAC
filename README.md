## 🚀 Run
```bash
# docker related (used for yonghao)
docker build --platform linux/amd64 -t yonghaolin/rbac:latest .
docker push yonghaolin/rbac:latest

# cloud run (used for yonghao)
gcloud run deploy rbac-service \
  --image docker.io/yonghaolin/rbac:latest \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars MS1_BASE_URL="https://donor-registry-service-730071231868.us-central1.run.app" \
  --set-env-vars MS2_BASE_URL="https://recipient-waitlist-service-695815011556.us-east1.run.app" \
  --set-env-vars MS3_BASE_URL="http://34.26.41.192:8000"
```
## 🚀 Run
```bash
gcloud api-gateway apis create cloud-api \
  --project=cloud-computing-478420

gcloud api-gateway api-configs create cloud-config-v3 \
  --api=cloud-api \
  --openapi-spec=openapi.yaml \
  --project=cloud-computing-478420

gcloud api-gateway gateways update cloud-gateway \
  --api=cloud-api \
  --api-config=cloud-config-v3 \
  --location=us-central1 \
  --project=cloud-computing-478420

gcloud api-gateway gateways describe cloud-gateway \
  --location=us-central1 \
  --project=cloud-computing-478420 \
  --format="value(defaultHostname)"

```
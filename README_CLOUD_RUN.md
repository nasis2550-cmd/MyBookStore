# Deploy to Google Cloud Run (Public URL)

This repository includes a Dockerfile to deploy the Flask app to Cloud Run.

## Prerequisites
- Google Cloud project created and billing enabled
- gcloud CLI installed and authenticated
- Enable Cloud Build and Cloud Run APIs

```powershell
# One-time
gcloud auth login
gcloud auth application-default login
# Set project and region (change to your project and preferred region)
gcloud config set project <YOUR_PROJECT_ID>
gcloud config set run/region asia-southeast1
# Enable services
gcloud services enable run.googleapis.com cloudbuild.googleapis.com
```

## Build and Deploy

```powershell
# From the project root (this folder)
# Build container and push to Artifact Registry (or GCR for legacy)
# Option A: Artifact Registry (recommended)
gcloud artifacts repositories create my-repo --repository-format=docker --location=asia-southeast1 --description="Docker repo" --async
# If repo already exists, you can skip the creation

# Configure Docker to use gcloud as a credential helper
gcloud auth configure-docker asia-southeast1-docker.pkg.dev

# Build & push
$IMAGE="asia-southeast1-docker.pkg.dev/<YOUR_PROJECT_ID>/my-repo/projectpepo:latest"
gcloud builds submit --tag $IMAGE

# Deploy to Cloud Run (public)
gcloud run deploy projectpepo --image $IMAGE --platform managed --allow-unauthenticated --port 8080
```

The output will contain a service URL such as:
```
https://projectpepo-xxxxx-asia-southeast1.run.app
```
Open that URL to use the site.

## Custom Domain (optional)

```powershell
# Map your domain to the Cloud Run service
# 1) Verify domain
gcloud domains verify <your-domain.com>
# 2) Create domain mapping (it shows DNS records to add)
gcloud run domain-mappings create --service projectpepo --domain <your-domain.com>
```

Add the shown DNS records at your DNS provider. Wait for propagation; then the custom domain will point to your Cloud Run service.

## Notes
- The app binds to `PORT` env var (default 8080). Cloud Run configures this automatically.
- Static files (HTML/CSS/JS/images) are bundled into the container and served by Flask.
- For larger uploads, adjust `MAX_UPLOAD_MB` env var if needed.

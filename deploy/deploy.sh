#!/bin/bash
# ============================================================================
#                    ☁️ LIFECYCLE GCP DEPLOYMENT SCRIPT
#                    Automated deployment to GKE or Cloud Run
# ============================================================================
# Usage:
#   ./deploy.sh gke     # Deploy to GKE
#   ./deploy.sh run     # Deploy to Cloud Run
#   ./deploy.sh all     # Deploy all services
# ============================================================================

set -e

# Configuration - UPDATE THESE VALUES
PROJECT_ID="${GCP_PROJECT_ID:-your-project-id}"
REGION="${GCP_REGION:-europe-west1}"
CLUSTER_NAME="${GKE_CLUSTER:-lifecycle-cluster}"
REGISTRY="gcr.io/${PROJECT_ID}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check prerequisites
check_prerequisites() {
    log_info "Checking prerequisites..."
    
    command -v gcloud >/dev/null 2>&1 || { log_error "gcloud CLI required"; exit 1; }
    command -v kubectl >/dev/null 2>&1 || { log_error "kubectl required for GKE"; exit 1; }
    command -v docker >/dev/null 2>&1 || { log_error "docker required for building"; exit 1; }
    
    # Authenticate
    gcloud auth configure-docker --quiet
    
    log_info "Prerequisites OK"
}

# Build and push Docker images
build_images() {
    log_info "Building Docker images..."
    
    # Build lifecycle-core
    log_info "Building lifecycle-core..."
    docker build -t ${REGISTRY}/lifecycle-core:latest ./lifecycle-core
    docker push ${REGISTRY}/lifecycle-core:latest
    
    # Build lifecycle-engine
    log_info "Building lifecycle-engine..."
    docker build -t ${REGISTRY}/lifecycle-engine:latest ./lifecycle-engine
    docker push ${REGISTRY}/lifecycle-engine:latest
    
    # Build lifecycle-web
    log_info "Building lifecycle-web..."
    docker build -t ${REGISTRY}/lifecycle-web:latest ./lifecycle-web
    docker push ${REGISTRY}/lifecycle-web:latest
    
    log_info "All images built and pushed"
}

# Deploy to GKE
deploy_gke() {
    log_info "Deploying to GKE cluster: ${CLUSTER_NAME}"
    
    # Get cluster credentials
    gcloud container clusters get-credentials ${CLUSTER_NAME} \
        --region ${REGION} \
        --project ${PROJECT_ID}
    
    # Apply namespace and config
    log_info "Creating namespace and configuration..."
    kubectl apply -f deploy/kubernetes/namespace.yaml
    kubectl apply -f deploy/kubernetes/configmap.yaml
    
    # Apply secrets (user must update secrets.yaml first!)
    log_warn "Applying secrets - make sure secrets.yaml is configured!"
    kubectl apply -f deploy/kubernetes/secrets.yaml
    
    # Deploy infrastructure
    log_info "Deploying Redis..."
    kubectl apply -f deploy/kubernetes/redis.yaml
    
    log_info "Deploying PostgreSQL..."
    kubectl apply -f deploy/kubernetes/postgres.yaml
    
    # Wait for database to be ready
    log_info "Waiting for PostgreSQL to be ready..."
    kubectl wait --for=condition=ready pod -l app=postgres -n lifecycle --timeout=120s
    
    # Deploy services
    log_info "Deploying lifecycle-core..."
    kubectl apply -f deploy/kubernetes/core-deployment.yaml
    
    log_info "Deploying lifecycle-engine..."
    kubectl apply -f deploy/kubernetes/engine-deployment.yaml
    
    # Apply ingress
    log_info "Configuring Ingress..."
    kubectl apply -f deploy/kubernetes/ingress.yaml
    
    log_info "GKE deployment complete!"
    
    # Show status
    kubectl get pods -n lifecycle
    kubectl get services -n lifecycle
    kubectl get ingress -n lifecycle
}

# Deploy to Cloud Run
deploy_cloudrun() {
    log_info "Deploying to Cloud Run in ${REGION}"
    
    # Create secrets in Secret Manager if not exists
    log_info "Setting up secrets in Secret Manager..."
    
    # Deploy core service
    log_info "Deploying lifecycle-core..."
    gcloud run services replace deploy/cloudrun/core-service.yaml \
        --region ${REGION} \
        --project ${PROJECT_ID}
    
    # Make service publicly accessible (or use IAM)
    gcloud run services add-iam-policy-binding lifecycle-core \
        --region ${REGION} \
        --member="allUsers" \
        --role="roles/run.invoker" \
        --project ${PROJECT_ID}
    
    log_info "Cloud Run deployment complete!"
    
    # Get service URL
    gcloud run services describe lifecycle-core \
        --region ${REGION} \
        --format="value(status.url)"
}

# Create GCP Secret Manager secrets from .env
setup_secrets() {
    log_info "Setting up GCP Secret Manager secrets..."
    
    if [ ! -f .env ]; then
        log_error ".env file not found!"
        exit 1
    fi
    
    # Read .env and create secrets
    while IFS='=' read -r key value; do
        # Skip comments and empty lines
        [[ $key =~ ^#.*$ ]] && continue
        [[ -z $key ]] && continue
        
        # Create or update secret
        echo -n "$value" | gcloud secrets create "lifecycle-${key,,}" \
            --data-file=- \
            --replication-policy="automatic" \
            --project ${PROJECT_ID} 2>/dev/null || \
        echo -n "$value" | gcloud secrets versions add "lifecycle-${key,,}" \
            --data-file=- \
            --project ${PROJECT_ID}
        
        log_info "Secret lifecycle-${key,,} created/updated"
    done < .env
}

# Main
main() {
    case "${1:-}" in
        gke)
            check_prerequisites
            build_images
            deploy_gke
            ;;
        run|cloudrun)
            check_prerequisites
            build_images
            deploy_cloudrun
            ;;
        build)
            check_prerequisites
            build_images
            ;;
        secrets)
            setup_secrets
            ;;
        all)
            check_prerequisites
            build_images
            deploy_gke
            deploy_cloudrun
            ;;
        *)
            echo "Usage: $0 {gke|run|build|secrets|all}"
            echo ""
            echo "Commands:"
            echo "  gke      - Deploy to Google Kubernetes Engine"
            echo "  run      - Deploy to Cloud Run"
            echo "  build    - Build and push Docker images only"
            echo "  secrets  - Create secrets in GCP Secret Manager from .env"
            echo "  all      - Deploy to both GKE and Cloud Run"
            exit 1
            ;;
    esac
}

main "$@"

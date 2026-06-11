# VERSION defines the base tag (like 'latest' or 'v1.0.0')
VERSION ?= latest

# GIT_SHA automatically fetches the short commit hash
GIT_SHA := $(shell git rev-parse --short HEAD)

# Image registry URL
REGISTRY ?= 634705596513.dkr.ecr.eu-central-1.amazonaws.com/legal

# Default target: build and push everything
all: build push

##@ General

help: ## Display this help.
	@awk 'BEGIN {FS = ":.*##"; printf "\nUsage:\n  make \033[36m<target>\033[0m\n"} /^[a-zA-Z_0-9-]+:.*?##/ { printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2 } /^##@/ { printf "\n\033[1m%s\033[0m\n", substr($$0, 5) } ' $(MAKEFILE_LIST)

##@ Development

build: ## Build Docker images with latest and git short SHA tags
	docker build . -t ${REGISTRY}:backend-${VERSION} -t ${REGISTRY}:backend-${GIT_SHA} 

push: ## Push Docker images with latest and git short SHA tags
	docker push ${REGISTRY}:backend-${VERSION}
	docker push ${REGISTRY}:backend-${GIT_SHA}

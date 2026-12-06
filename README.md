# open-tap

# 1. Rebuild the image with the test plan included
docker build --no-cache -t opentap-kfp:v1 .

# 2. Verify the file exists inside the image
docker run --rm --entrypoint ls opentap-kfp:v1.0 -la /opt/tap/plans/

# 3. Reload the updated image into your kubeflow cluster
kind load docker-image opentap-kfp:v1.0 --name kubeflow

# 4. Create or Update the ConfigMap from WSL2

Whenever you create or edit a .TapPlan file locally, push it directly to Kubernetes without rebuilding your container:
kubectl create configmap opentap-test-plans --from-file=MyPlan.TapPlan=./plans/MyPlan.TapPlan -n kubeflow --dry-run=client -o yaml | kubectl apply -f -

#5 Error validation
kubectl get pods -n kubeflow | grep opentap
kubectl describe pod opentap-validation-pipeline-zjp5l-system-container-impl-153538528 -n kubeflow | grep -A 5 -E "Image:|Events:"
kubectl logs opentap-validation-pipeline-zjp5l-system-container-impl-153538528 -n kubeflow -c main


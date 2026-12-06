# 1. Create the missing directory inside all kind nodes
for node in $(kind get nodes --name kubeflow); do
  docker exec "$node" mkdir -p /usr/lib/wsl/drivers/nvbl.inf_amd64_unknown
done    
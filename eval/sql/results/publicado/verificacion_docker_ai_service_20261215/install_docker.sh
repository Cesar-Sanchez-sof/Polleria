#!/bin/bash
# Instala Docker Engine desde el repositorio oficial de Docker (Ubuntu 24.04 noble). Ejecutar con sudo.
set -euo pipefail
. /etc/os-release
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu ${VERSION_CODENAME} stable" > /etc/apt/sources.list.d/docker.list
cat /etc/apt/sources.list.d/docker.list
apt-get update
apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin
systemctl enable --now docker
usermod -aG docker ronaldo
docker --version
systemctl is-active docker
echo "LISTO: ahora ejecuta 'wsl --shutdown' en PowerShell"

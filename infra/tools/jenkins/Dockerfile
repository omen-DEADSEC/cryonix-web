# Cryonix Jenkins: official Jenkins LTS (Java 21) + every tool the pipelines call.
# Tools come from their official package repositories or release downloads; the versions that
# were installed are listed in /usr/local/share/cryonix-tool-versions.txt (also printed at build).
# Built and started by infra/tools/setup.sh; configuration is code (casc/), nothing is clicked.
FROM jenkins/jenkins:lts-jdk21

USER 0:0
SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# ---------- Base tools, Docker CLI (the server's Docker engine is used through its socket) ----------
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       ca-certificates curl gnupg unzip jq git openssl shellcheck python3 lsb-release \
    && install -m 0755 -d /etc/apt/keyrings \
    && curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc \
    && echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/debian $(lsb_release -cs) stable" \
       > /etc/apt/sources.list.d/docker.list \
    # kubectl from the Kubernetes 1.36 package repository (same minor version as the cluster)
    && curl -fsSL https://pkgs.k8s.io/core:/stable:/v1.36/deb/Release.key | gpg --dearmor -o /etc/apt/keyrings/kubernetes.gpg \
    && echo "deb [signed-by=/etc/apt/keyrings/kubernetes.gpg] https://pkgs.k8s.io/core:/stable:/v1.36/deb/ /" \
       > /etc/apt/sources.list.d/kubernetes.list \
    # Terraform from HashiCorp's repository
    && curl -fsSL https://apt.releases.hashicorp.com/gpg | gpg --dearmor -o /etc/apt/keyrings/hashicorp.gpg \
    && echo "deb [signed-by=/etc/apt/keyrings/hashicorp.gpg] https://apt.releases.hashicorp.com $(lsb_release -cs) main" \
       > /etc/apt/sources.list.d/hashicorp.list \
    # Trivy from Aqua Security's repository
    && curl -fsSL https://aquasecurity.github.io/trivy-repo/deb/public.key | gpg --dearmor -o /etc/apt/keyrings/trivy.gpg \
    && echo "deb [signed-by=/etc/apt/keyrings/trivy.gpg] https://aquasecurity.github.io/trivy-repo/deb generic main" \
       > /etc/apt/sources.list.d/trivy.list \
    # k6 from Grafana's repository
    && curl -fsSL https://dl.k6.io/key.gpg | gpg --dearmor -o /etc/apt/keyrings/k6.gpg \
    && echo "deb [signed-by=/etc/apt/keyrings/k6.gpg] https://dl.k6.io/deb stable main" \
       > /etc/apt/sources.list.d/k6.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends \
       docker-ce-cli docker-buildx-plugin kubectl terraform trivy k6 \
    && rm -rf /var/lib/apt/lists/*

# ---------- Single-binary tools (latest release at build time) ----------
RUN set -e; \
    latest() { curl -fsSI "https://github.com/$1/releases/latest" | tr -d '\r' | awk -F/ 'tolower($1) ~ /^location:/ {print $NF}'; }; \
    # kustomize
    v="$(latest kubernetes-sigs/kustomize)"; v="${v#kustomize/}"; \
    curl -fsSL "https://github.com/kubernetes-sigs/kustomize/releases/download/kustomize%2F${v}/kustomize_${v}_linux_amd64.tar.gz" | tar -xz -C /usr/local/bin kustomize; \
    # kubeconform
    curl -fsSL https://github.com/yannh/kubeconform/releases/latest/download/kubeconform-linux-amd64.tar.gz | tar -xz -C /usr/local/bin kubeconform; \
    # hadolint
    v="$(latest hadolint/hadolint)"; \
    curl -fsSL -o /usr/local/bin/hadolint "https://github.com/hadolint/hadolint/releases/download/${v}/hadolint-linux-x86_64" \
      || curl -fsSL -o /usr/local/bin/hadolint "https://github.com/hadolint/hadolint/releases/download/${v}/hadolint-Linux-x86_64"; \
    chmod +x /usr/local/bin/hadolint; \
    # gitleaks
    v="$(latest gitleaks/gitleaks)"; \
    curl -fsSL "https://github.com/gitleaks/gitleaks/releases/download/${v}/gitleaks_${v#v}_linux_x64.tar.gz" | tar -xz -C /usr/local/bin gitleaks; \
    # AWS CLI v2
    curl -fsSL -o /tmp/awscli.zip https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip; \
    unzip -q /tmp/awscli.zip -d /tmp; /tmp/aws/install; rm -rf /tmp/aws /tmp/awscli.zip

# SonarScanner runs as its official container (wrapper keeps the workspace paths identical)
COPY bin/sonar-scanner /usr/local/bin/sonar-scanner
RUN chmod 0755 /usr/local/bin/sonar-scanner

# Record what was installed
RUN { \
      echo "docker $(docker --version)"; echo "buildx $(docker buildx version)"; \
      echo "kubectl $(kubectl version --client 2>/dev/null | head -1)"; echo "kustomize $(kustomize version)"; \
      echo "kubeconform $(kubeconform -v)"; echo "hadolint $(hadolint --version)"; echo "gitleaks $(gitleaks version)"; \
      echo "trivy $(trivy --version | head -1)"; echo "k6 $(k6 version | head -1)"; terraform version | head -1; \
      aws --version; echo "shellcheck $(shellcheck --version | sed -n 2p)"; \
    } | tee /usr/local/share/cryonix-tool-versions.txt

# ---------- Jenkins plugins and Configuration as Code ----------
USER 1000:1000
COPY --chown=jenkins:jenkins plugins.txt /usr/share/jenkins/ref/plugins.txt
RUN jenkins-plugin-cli --plugin-file /usr/share/jenkins/ref/plugins.txt
COPY --chown=jenkins:jenkins casc/ /usr/share/jenkins/casc/

ENV CASC_JENKINS_CONFIG=/usr/share/jenkins/casc \
    JAVA_OPTS="-Djenkins.install.runSetupWizard=false -Xmx1g -Dhudson.plugins.git.GitSCM.ALLOW_LOCAL_CHECKOUT=false"

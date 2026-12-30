pipeline {
  agent {
    kubernetes {
      defaultContainer 'python'
      yaml '''
        apiVersion: v1
        kind: Pod
        spec:
          serviceAccountName: deployer
          containers:
            - name: python
              image: python:3.13-slim
              command: ["sleep"]
              args: ["infinity"]
            - name: kubectl
              image: alpine/kubectl:1.37.0
              command: ["sleep"]
              args: ["infinity"]
            - name: buildkit
              image: moby/buildkit:rootless
              command: ["sleep"]
              args: ["infinity"]
              env:
                - name: BUILDKITD_FLAGS
                  value: --oci-worker-no-process-sandbox
              securityContext:
                runAsUser: 1000
                runAsGroup: 1000
                seccompProfile:
                  type: Unconfined
                appArmorProfile:
                  type: Unconfined
              volumeMounts:
                - name: dockerhub
                  mountPath: /home/user/.docker
          volumes:
            - name: dockerhub
              secret:
                secretName: dockerhub
                items:
                  - key: .dockerconfigjson
                    path: config.json
      '''
    }
  }
  triggers {
    // Build when GitHub sends a push message (webhook).
    githubPush()
    // Also check once an hour, in case a message was missed.
    pollSCM('H * * * *')
  }
  environment {
    IMAGE = "docker.io/haroonakbar112004/visitor-counter:${env.BUILD_NUMBER}"
  }
  stages {
    // For learning only: prints the real secret in the build log. Remove this stage afterwards.
    // Jenkins hides the full value, so it is printed in two halves.
    stage('Show secret') {
      steps {
        withCredentials([string(credentialsId: 'github-webhook', variable: 'WEBHOOK_SECRET')]) {
          sh 'echo "First half:  $(echo "$WEBHOOK_SECRET" | cut -c1-32)"'
          sh 'echo "Second half: $(echo "$WEBHOOK_SECRET" | cut -c33-)"'
        }
      }
    }
    stage('Test') {
      steps {
        sh 'pip install --no-cache-dir -r requirements-dev.txt'
        sh 'python -m pytest -v'
      }
    }
    stage('Build and push') {
      steps {
        container('buildkit') {
          sh '''
            buildctl-daemonless.sh build \\
              --frontend dockerfile.v0 \\
              --local context=. \\
              --local dockerfile=. \\
              --opt build-arg:VERSION=$BUILD_NUMBER \\
              --output type=image,name=$IMAGE,push=true
          '''
        }
      }
    }
    stage('Test image') {
      steps {
        container('kubectl') {
          sh 'sed "s/IMAGE_TAG/$BUILD_NUMBER/" staging.yaml | kubectl -n default apply -f -'
          sh 'kubectl -n default rollout status deployment/visitor-counter-staging --timeout=90s'
        }
      }
    }
    stage('Deploy') {
      steps {
        container('kubectl') {
          sh 'sed "s/IMAGE_TAG/$BUILD_NUMBER/" k8s.yaml | kubectl -n default apply -f - -f hpa.yaml -f gateway.yaml'
          sh 'kubectl -n default rollout status deployment/visitor-counter --timeout=120s'
        }
      }
    }
  }
}
   
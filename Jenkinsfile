pipeline {
  agent {
    kubernetes {
      defaultContainer 'python'
      yaml '''
        apiVersion: v1
        kind: Pod
        spec:
          containers:
            - name: python
              image: python:3.13-slim
              command: ["sleep"]
              args: ["infinity"]
      '''
    }
  }
  stages {
    stage('Test') {
      steps {
        sh 'pip install --no-cache-dir -r requirements-dev.txt'
        sh 'python -m pytest -v'
      }
    }
  }
}

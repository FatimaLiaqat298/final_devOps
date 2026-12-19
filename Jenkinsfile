pipeline {
    agent any

    environment {
        DOCKERHUB_USER       = 'fatimaliaqat298'
        APP_SERVER_IP        = '54.204.242.82'
        TAG                  = "${env.BUILD_NUMBER}"
        COMPOSE_PROJECT_NAME = 'ci'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                sh 'chmod +x scripts/dc.sh'
            }
        }

        stage('SonarQube Scan') {
            steps {
                withCredentials([string(credentialsId: 'sonar-token', variable: 'SONAR_TOKEN')]) {
                    sh '''
                        mkdir -p "${WORKSPACE}/.sonar-cache" "${WORKSPACE}/.scannerwork"
                        docker run --rm --network host \
                          -u $(id -u):$(id -g) \
                          -e SONAR_HOST_URL=http://localhost:9000 \
                          -e SONAR_TOKEN="${SONAR_TOKEN}" \
                          -e SONAR_USER_HOME=/tmp/sonar-cache \
                          -v "${WORKSPACE}:/usr/src" \
                          -v "${WORKSPACE}/.sonar-cache:/tmp/sonar-cache" \
                          -v "${WORKSPACE}/.scannerwork:/tmp/.scannerwork" \
                          sonarsource/sonar-scanner-cli \
                          -Dsonar.qualitygate.wait=true \
                          -Dsonar.working.directory=/tmp/.scannerwork
                    '''
                }
            }
        }

        stage('Build Images') {
            steps {
                sh './scripts/dc.sh build'
            }
        }

        stage('Trivy Scan') {
            steps {
                sh '''
                    for IMG in todo-backend todo-frontend; do
                      echo "=== Trivy report (HIGH, CRITICAL) for $IMG ==="
                      docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
                        -v trivy-cache:/root/.cache/ aquasec/trivy:latest image \
                        --severity HIGH,CRITICAL --ignore-unfixed --no-progress \
                        $DOCKERHUB_USER/$IMG:$TAG

                      echo "=== Trivy gate: fail on CRITICAL for $IMG ==="
                      docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
                        -v trivy-cache:/root/.cache/ aquasec/trivy:latest image \
                        --severity CRITICAL --ignore-unfixed --exit-code 1 --no-progress \
                        $DOCKERHUB_USER/$IMG:$TAG
                    done
                '''
            }
        }

        stage('Selenium Tests') {
            steps {
                sh '''
                    ./scripts/dc.sh up -d
                    OK=0
                    for i in $(seq 1 40); do
                      if curl -sf http://localhost:8081/api/health; then OK=1; break; fi
                      sleep 3
                    done
                    [ "$OK" = "1" ] || { echo "App did not start"; exit 1; }

                    docker build -t selenium-tests:$TAG tests
                    docker run --rm --network ci_default -e BASE_URL=http://frontend selenium-tests:$TAG
                '''
            }
        }

        stage('Push Images') {
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub-creds',
                                                  usernameVariable: 'DH_USER',
                                                  passwordVariable: 'DH_PASS')]) {
                    sh '''
                        echo "$DH_PASS" | docker login -u "$DH_USER" --password-stdin
                        for IMG in todo-backend todo-frontend; do
                          docker push $DOCKERHUB_USER/$IMG:$TAG
                          docker tag  $DOCKERHUB_USER/$IMG:$TAG $DOCKERHUB_USER/$IMG:latest
                          docker push $DOCKERHUB_USER/$IMG:latest
                        done
                    '''
                }
            }
        }

        stage('Deploy to Kubernetes') {
            steps {
                withCredentials([sshUserPrivateKey(credentialsId: 'ssh-key',
                                                   keyFileVariable: 'SSH_KEY_PATH',
                                                   usernameVariable: 'SSH_USER')]) {
                    sh '''
                        export ANSIBLE_HOST_KEY_CHECKING=False
                        ansible-playbook -i "$APP_SERVER_IP," -u "$SSH_USER" \
                          --private-key "$SSH_KEY_PATH" \
                          ansible/deploy.yml \
                          -e dockerhub_user=$DOCKERHUB_USER -e image_tag=$TAG
                    '''
                }
            }
        }
    }

    post {
        always {
            sh './scripts/dc.sh down -v || true'
            sh 'docker image prune -f || true'
        }
    }
}

// TaskBoard pipeline for Jenkins. Deploys to the same Azure web app as GitHub Actions.
// Normal run: all eight stages. Rollback run: set ROLLBACK_TAG (e.g. jenkins-a1b2c3d);
// the build stages are skipped and that image is deployed and verified instead.
pipeline {
    agent any

    parameters {
        string(name: 'ROLLBACK_TAG', defaultValue: '',
               description: 'Leave empty for a normal build. To roll back, enter an existing image tag such as jenkins-a1b2c3d or gha-a1b2c3d.')
    }

    triggers {
        pollSCM('H/2 * * * *')   // check GitHub every 2 minutes
        githubPush()             // and build at once when the GitHub webhook calls /github-webhook/
    }

    options {
        disableConcurrentBuilds()
        timestamps()
        timeout(time: 30, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '30'))
    }

    environment {
        DOCKERHUB_USER       = 'maimoona123khan'
        IMAGE                = "${DOCKERHUB_USER}/taskboard"
        AZURE_RESOURCE_GROUP = 'rg-taskboard'
        AZURE_WEBAPP_NAME    = 'taskboard-maimoona'
        APP_URL              = "https://${AZURE_WEBAPP_NAME}.azurewebsites.net"
    }

    stages {
        stage('Source Code Checkout') {
            steps {
                checkout scm
                script {
                    env.COMMIT = sh(script: 'git rev-parse HEAD', returnStdout: true).trim()
                    env.SHORT_COMMIT = env.COMMIT.take(7)
                    env.TAG = params.ROLLBACK_TAG?.trim() ? params.ROLLBACK_TAG.trim() : "jenkins-${env.SHORT_COMMIT}"
                    currentBuild.description = params.ROLLBACK_TAG?.trim() ? "ROLLBACK to ${env.TAG}" : "Deploy ${env.TAG}"
                }
                echo "Commit ${env.COMMIT}, image tag ${env.TAG}"
            }
        }

        stage('Dependency Installation') {
            when { expression { !params.ROLLBACK_TAG?.trim() } }
            steps {
                sh '''
                    python3 -m venv .venv
                    .venv/bin/pip install --quiet --upgrade pip
                    .venv/bin/pip install --quiet -r requirements-dev.txt
                '''
            }
        }

        stage('Build') {
            when { expression { !params.ROLLBACK_TAG?.trim() } }
            steps {
                // Python is not compiled ahead of time; "build" = lint + byte-compile every module.
                sh '''
                    .venv/bin/ruff check .
                    .venv/bin/ruff format --check .
                    .venv/bin/python -m compileall -q taskboard wsgi.py
                '''
            }
        }

        stage('Testing') {
            when { expression { !params.ROLLBACK_TAG?.trim() } }
            steps {
                sh '.venv/bin/python -m pytest --junitxml=test-results.xml'
            }
            post {
                always { junit 'test-results.xml' }
            }
        }

        stage('Docker Build') {
            when { expression { !params.ROLLBACK_TAG?.trim() } }
            steps {
                sh '''
                    docker build --platform linux/amd64 \
                      --build-arg GIT_COMMIT="$COMMIT" \
                      --build-arg BUILD_NUMBER="jenkins-$BUILD_NUMBER" \
                      --build-arg PIPELINE=jenkins \
                      --build-arg BUILD_TIME="$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
                      -t "$IMAGE:$TAG" -t "$IMAGE:latest" .
                '''
            }
        }

        stage('Image Publishing') {
            when { expression { !params.ROLLBACK_TAG?.trim() } }
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub',
                                                  usernameVariable: 'DH_USER', passwordVariable: 'DH_TOKEN')]) {
                    sh '''
                        export DOCKER_CONFIG="$WORKSPACE/.docker"
                        echo "$DH_TOKEN" | docker login -u "$DH_USER" --password-stdin
                        docker push "$IMAGE:$TAG"
                        docker push "$IMAGE:latest"
                        docker logout
                    '''
                }
            }
        }

        stage('Deployment') {
            steps {
                withCredentials([
                    usernamePassword(credentialsId: 'azure-sp', usernameVariable: 'AZ_CLIENT_ID', passwordVariable: 'AZ_CLIENT_SECRET'),
                    string(credentialsId: 'azure-tenant', variable: 'AZ_TENANT_ID')
                ]) {
                    sh '''
                        if [ -n "$AZ_CLIENT_SECRET" ]; then
                            echo "Signing in as the service principal (least privilege)"
                            az login --service-principal -u "$AZ_CLIENT_ID" -p "$AZ_CLIENT_SECRET" --tenant "$AZ_TENANT_ID" --allow-no-subscriptions -o none
                        else
                            # The university tenant blocks service principals for students (see docs/AZURE.md),
                            # so Jenkins uses the Azure CLI session stored once with:
                            #   docker exec -it jenkins az login --use-device-code
                            echo "No service principal configured: using the stored Azure CLI session"
                        fi
                        az account set --subscription "$AZURE_SUBSCRIPTION_ID"
                        bash scripts/deploy.sh "$IMAGE:$TAG"
                    '''
                }
            }
        }

        stage('Verification') {
            steps {
                script {
                    // A rollback tag looks like jenkins-<commit> or gha-<commit>: expect that commit.
                    def expected = params.ROLLBACK_TAG?.trim() ? env.TAG.tokenize('-').last() : env.COMMIT
                    def ok = sh(script: "bash scripts/verify.sh \"$APP_URL\" \"${expected}\"", returnStatus: true) == 0
                    if (!ok) {
                        def previous = readFile('.previous-image').trim()
                        echo "Verification failed. Restoring the previous image: ${previous}"
                        sh "bash scripts/rollback.sh \"${previous}\""
                        error("Deployment of ${env.TAG} failed verification and was rolled back to ${previous}.")
                    }
                }
            }
        }
    }

    post {
        success { echo "Live at ${env.APP_URL} with image ${env.IMAGE}:${env.TAG}" }
        failure { echo 'Pipeline failed. Check the stage logs above.' }
        always {
            cleanWs(deleteDirs: true, notFailBuild: true)
        }
    }
}

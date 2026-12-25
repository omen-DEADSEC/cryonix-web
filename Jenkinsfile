// ============================================================================================
// Cryonix CI pipeline
// Runs on every branch except staging, main and deploy/production, and only for pushes made by
// GitHub user omen-DEADSEC. Checks, tests, scans and builds; never pushes images or deploys.
// The heavy lifting is in jenkins/scripts/*.sh so it can be tested outside Jenkins.
// ============================================================================================
pipeline {
    agent any

    options {
        timestamps()
        ansiColor('xterm')
        timeout(time: 60, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '30', artifactNumToKeepStr: '10'))
        disableConcurrentBuilds()
    }

    parameters {
        string(name: 'ref', defaultValue: 'refs/heads/develop', description: 'Branch to check (filled in by the GitHub webhook)')
        string(name: 'before', defaultValue: '', description: 'Previous commit of the push (webhook); empty = check everything')
        string(name: 'after', defaultValue: '', description: 'Pushed commit (webhook); empty = branch tip')
    }

    triggers {
        GenericTrigger(
            genericVariables: [
                [key: 'ref', value: '$.ref'],
                [key: 'before', value: '$.before'],
                [key: 'after', value: '$.after'],
                [key: 'pusher', value: '$.pusher.name'],
            ],
            tokenCredentialId: 'github-webhook-token',
            causeString: 'GitHub push to $ref by $pusher',
            regexpFilterText: '$ref $pusher',
            regexpFilterExpression: '^refs/heads/(?!(staging|main|deploy/production) )\\S+ omen-DEADSEC$',
            printContributedVariables: false,
            printPostContent: false
        )
    }

    environment {
        SLACK_CHANNEL = '#finalyearproject'
        DOCKER_BUILDKIT = '1'
    }

    stages {
        stage('1. Checkout and changes') {
            steps {
                checkout scm
                script {
                    if (params.after?.trim()) {
                        sh "git checkout -q ${params.after.trim()}"
                    }
                    env.SHORT_SHA = sh(script: 'git rev-parse --short=7 HEAD', returnStdout: true).trim()
                    env.BRANCH = params.ref.replaceFirst('^refs/heads/', '')
                    env.SERVICES = sh(
                        script: "bash jenkins/scripts/changed-services.sh '${params.before ?: ''}' HEAD | tr '\\n' ' '",
                        returnStdout: true
                    ).trim()
                    currentBuild.displayName = "#${env.BUILD_NUMBER} ${env.BRANCH} @ ${env.SHORT_SHA}"
                    currentBuild.description = env.SERVICES ? "services: ${env.SERVICES}" : 'no service code changed'
                    echo "Changed services: ${env.SERVICES ?: 'none'}"
                }
            }
        }

        stage('2. Secret scan') {
            steps {
                sh '''
                    mkdir -p reports
                    range=""
                    if [ -n "$before" ] && git cat-file -e "${before}^{commit}" 2>/dev/null; then
                        range="--log-opts=${before}..HEAD"
                    fi
                    gitleaks git --no-banner --redact $range --report-format json --report-path reports/gitleaks.json .
                '''
            }
        }

        stage('3. Lint delivery files') {
            steps {
                sh 'bash jenkins/scripts/validate-config.sh'
            }
        }

        stage('4. Unit tests') {
            when { expression { env.SERVICES } }
            parallel {
                stage('Backend') {
                    when { expression { env.SERVICES.contains('backend') } }
                    steps { sh 'bash jenkins/scripts/test-backend.sh' }
                }
                stage('Model service') {
                    when { expression { env.SERVICES.contains('model-service') } }
                    steps { sh 'bash jenkins/scripts/test-model-service.sh' }
                }
                stage('Frontend') {
                    when { expression { env.SERVICES.contains('frontend') } }
                    steps { sh 'bash jenkins/scripts/test-frontend.sh' }
                }
            }
        }

        stage('5. SonarQube') {
            steps {
                withSonarQubeEnv('sonarqube') {
                    sh 'sonar-scanner -Dsonar.projectVersion="$SHORT_SHA" -Dsonar.scm.revision="$(git rev-parse HEAD)"'
                }
                timeout(time: 10, unit: 'MINUTES') {
                    script {
                        def gate = waitForQualityGate()
                        if (gate.status != 'OK') {
                            withSonarQubeEnv('sonarqube') { sh 'bash jenkins/scripts/sonar-report.sh' }
                            error "SonarQube quality gate: ${gate.status}. The reasons are listed above."
                        }
                    }
                }
            }
        }

        stage('6. Dependency audit') {
            when { expression { env.SERVICES } }
            steps {
                sh 'bash jenkins/scripts/audit-dependencies.sh $SERVICES'
            }
        }

        stage('7. Build images') {
            when { expression { env.SERVICES } }
            steps {
                sh 'bash jenkins/scripts/build-images.sh "" "$SHORT_SHA" $SERVICES'
            }
        }

        stage('8. Image scan') {
            when { expression { env.SERVICES } }
            steps {
                sh 'bash jenkins/scripts/scan-images.sh'
            }
        }
    }

    post {
        always {
            junit allowEmptyResults: true, testResults: 'reports/*tests*.xml'
            archiveArtifacts allowEmptyArchive: true, artifacts: 'reports/**'
            sh '''
                # CI images are never pushed: remove them so the disk does not fill up
                [ -f reports/images.txt ] && xargs -r docker image rm -f < reports/images.txt || true
            '''
        }
        failure {
            slackSend(channel: env.SLACK_CHANNEL, color: 'danger',
                message: ":x: CI failed: *${env.BRANCH}* @ `${env.SHORT_SHA}` (${env.BUILD_URL})")
        }
        fixed {
            slackSend(channel: env.SLACK_CHANNEL, color: 'good',
                message: ":white_check_mark: CI fixed: *${env.BRANCH}* @ `${env.SHORT_SHA}` (${env.BUILD_URL})")
        }
        cleanup {
            cleanWs(deleteDirs: true, disableDeferredWipeout: true, notFailBuild: true)
        }
    }
}

pipeline {
    agent any

    options {
        skipDefaultCheckout(true)
        timestamps()
        disableConcurrentBuilds()
        timeout(time: 20, unit: 'MINUTES')
    }

    environment {
        TARGET_IMAGE = 'dependencyguard:0.1'
    }

    stages {

        stage('Checkout') {
            steps {
                deleteDir()
                checkout scm
            }
        }

        stage('Validate') {
            steps {
                sh '''
                    set -eu

                    mkdir -p reports

                    bash -n scripts/generate-sbom.sh

                    test -s security/.syft-image
                    test -s security/approved-packages.json
                    test -s security/approved-image-id.txt

                    python3 -m py_compile \
                        scripts/analyze-sbom.py \
                        scripts/integrity-gate.py \
                        scripts/drift-gate.py
                '''
            }
        }

        stage('Automated Tests') {
            steps {
                sh '''
                    set -eu

                    python3 -m unittest discover \
                        -s tests -v \
                        > reports/ci-tests.txt 2>&1 \
                        || {
                            cat reports/ci-tests.txt
                            exit 1
                        }

                    cat reports/ci-tests.txt

                    grep -q "Ran 17 tests" \
                        reports/ci-tests.txt
                '''
            }
        }

        stage('Verify Target Image') {
            steps {
                sh '''
                    set -eu

                    docker image inspect "$TARGET_IMAGE" \
                        --format 'Image ID: {{.Id}}'

                    docker image inspect \
                        "$(cat security/.syft-image)" \
                        > /dev/null
                '''
            }
        }

        stage('Generate SBOM') {
            steps {
                sh '''
                    bash scripts/generate-sbom.sh \
                        "$TARGET_IMAGE"
                '''
            }
        }

        stage('Inventory Analysis') {
            steps {
                sh '''
                    python3 scripts/analyze-sbom.py \
                        reports/current.cdx.json
                '''
            }
        }

        stage('Dependency Drift Gate') {
            steps {
                sh '''
                    set -eu

                    python3 scripts/drift-gate.py \
                        reports/current.cdx.json \
                        security/approved-packages.json \
                        --report reports/ci-drift.json
                '''
            }
        }

        stage('Artifact Verification') {
            steps {
                sh '''
                    set -eu

                    sha256sum --check \
                        reports/current.sha256

                    cmp security/approved-image-id.txt \
                        reports/current-image-id.txt

                    echo "PASS: Approved image identity"
                '''
            }
        }

        stage('Release Eligibility') {
            steps {
                echo 'SupplyTrace security policy passed.'
                echo 'Release eligible under configured gates.'
            }
        }
    }

    post {
        always {
            archiveArtifacts(
                artifacts: 'reports/*.json,reports/*.txt,reports/*.sha256',
                allowEmptyArchive: true
            )
        }

        success {
            echo 'SupplyTrace CI completed successfully.'
        }

        failure {
            echo 'Release blocked. Review pipeline logs.'
        }
    }
}

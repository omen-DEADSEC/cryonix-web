// The four Cryonix pipelines (Job DSL, applied by Configuration as Code at every start).
// Each job reads its Jenkinsfile from GitHub for the branch in the "ref" parameter, which the
// GitHub webhook fills in. Only pushes by omen-DEADSEC pass the trigger filters.

def repo = 'https://github.com/omen-DEADSEC/cryonix-web.git'

// name, Jenkinsfile, default ref, description, filter on "$ref $pusher [$changed]"
def pipelines = [
    [name: 'cryonix-ci', script: 'Jenkinsfile', ref: 'refs/heads/develop',
     description: 'CI: every branch except staging, main, deploy/production. Checks, tests, scans, builds; no push, no deploy.',
     filterText: '$ref $pusher',
     filter: '^refs/heads/(?!(staging|main|deploy/production)$)\\S+ omen-DEADSEC$'],
    [name: 'cryonix-staging', script: 'jenkins/Jenkinsfile.staging', ref: 'refs/heads/staging',
     description: 'Staging: full checks, staging images, deploy to cryonix-staging, tests, your decision, clean-up.',
     filterText: '$ref $pusher',
     filter: '^refs/heads/staging omen-DEADSEC$'],
    [name: 'cryonix-production', script: 'jenkins/Jenkinsfile.production', ref: 'refs/heads/main',
     description: 'Production: verify staging approval, promote images, publish to deploy/production for Argo CD.',
     filterText: '$ref $pusher',
     filter: '^refs/heads/main omen-DEADSEC$'],
    [name: 'cryonix-infra', script: 'jenkins/Jenkinsfile.infra', ref: 'refs/heads/main',
     description: 'Infrastructure: Terraform plan, approval, apply; power-on / power-off / destroy.',
     filterText: '$ref $pusher $changed',
     filter: '^refs/heads/main omen-DEADSEC .*infra/terraform/.*$'],
]

pipelines.each { p ->
    pipelineJob(p.name) {
        description(p.description)
        logRotator {
            numToKeep(40)
            artifactNumToKeep(10)
        }
        parameters {
            stringParam('ref', p.ref, 'Branch (filled in by the GitHub webhook)')
        }
        properties {
            disableConcurrentBuilds()
            pipelineTriggers {
                triggers {
                    GenericTrigger {
                        genericVariables {
                            genericVariable {
                                key('ref')
                                value('$.ref')
                                expressionType('JSONPath')
                                regexpFilter('')
                                defaultValue('')
                            }
                            genericVariable {
                                key('before')
                                value('$.before')
                                expressionType('JSONPath')
                                regexpFilter('')
                                defaultValue('')
                            }
                            genericVariable {
                                key('after')
                                value('$.after')
                                expressionType('JSONPath')
                                regexpFilter('')
                                defaultValue('')
                            }
                            genericVariable {
                                key('pusher')
                                value('$.pusher.name')
                                expressionType('JSONPath')
                                regexpFilter('')
                                defaultValue('')
                            }
                            genericVariable {
                                key('changed')
                                value("\$.commits[*].['added','modified','removed'][*]")
                                expressionType('JSONPath')
                                regexpFilter('')
                                defaultValue('')
                            }
                        }
                        tokenCredentialId('github-webhook-token')
                        causeString('GitHub push to $ref by $pusher')
                        printContributedVariables(false)
                        printPostContent(false)
                        silentResponse(false)
                        regexpFilterText(p.filterText)
                        regexpFilterExpression(p.filter)
                    }
                }
            }
        }
        definition {
            cpsScm {
                scm {
                    git {
                        remote { url(repo) }
                        branch('${ref}')
                    }
                }
                scriptPath(p.script)
                lightweight(false)
            }
        }
    }
}

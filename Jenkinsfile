pipeline {
    agent { label 'docker-agent-alpine'}

    stages {    
    stage("Cleanup Workspace"){
        steps {
            cleanWs()
        }
    }
    stage("Checkout from SCM"){
        steps {
            git branch:'main', url:'https://github.com/markov-ngz/micro_auth.git'
        }
    }
    stage('Build') {
        steps {
            echo "Building.."
            sh '''
            echo "Building environment or trying to look like it"
            pip install -r requirements.txt
            '''
        }
    }
    stage('Test') {
        steps {
            echo "Testing.."
            sh '''
            pytest -v -s 
            '''
        }
    }
    }
}

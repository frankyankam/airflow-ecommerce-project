pipeline {
    agent any

    environment {
        WORKDIR = '/workspace'
    }

    stages {

        stage('Checkout') {
            steps {
                echo 'Recuperation du code depuis Git'
                checkout scm
            }
        }

        stage('Install dependencies') {
            steps {
                echo 'Installation des dependances Python'
                sh 'pip3 install --break-system-packages -r requirements.txt'
            }
        }

        stage('Run tests') {
            steps {
                echo 'Execution des tests avec pytest'
                sh 'python3 -m pytest tests/ -v'
            }
        }

        stage('Validate DAG') {
            steps {
                echo 'Validation syntaxique du DAG'
                sh 'python3 -m py_compile dags/*.py'
            }
        }

        stage('Deploy DAG') {
            steps {
                echo 'Verification du deploiement du DAG vers Airflow'
                sh 'docker exec airflow-scheduler ls /opt/airflow/dags/ecommerce_sales_pipeline.py'
            }
        }

        stage('Trigger DAG') {
            steps {
                echo 'Declenchement du DAG Airflow'
                sh 'docker exec airflow-scheduler airflow dags trigger ecommerce_sales_pipeline'
            }
        }

        stage('Verify MongoDB') {
            steps {
                echo 'Verification des donnees stockees dans MongoDB'
                sh 'docker exec mongodb mongosh ecommerce_analytics --eval "db.sales_metrics.countDocuments()"'
            }
        }
    }

    post {
        success {
            echo 'Pipeline execute avec succes'
        }
        failure {
            echo 'Le pipeline a echoue'
        }
    }
}
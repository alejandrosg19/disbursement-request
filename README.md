# Disbursements Request

## To run the project locally

* cd to the project folder
* pip install virtualenv (in case it is not installed yet)
* virtualenv venv (Just to create the virtualenv, it does not need to be created again)
* source venv/bin/activate (to activate the virtualenv)
* pip install -r requirements.txt
* to run the project: gunicorn config:app -b :8002 --reload --timeout 90
* to run celery: celery -A config.celery worker --loglevel=INFO 
* to run celery crontabs: celery -A config.celery beat 
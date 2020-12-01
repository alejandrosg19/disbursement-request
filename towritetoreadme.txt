cd to the project folder
pip install virtualenv
virtualenv venv (Just to create the virtualenv, it does not need to be crated again)
source venv/bin/activate (to activate the virtualenv)
to run the project: gunicorn config:app -b :8002 --reload
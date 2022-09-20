# Retention Service

## Environment
- Crear
    ```shell
    $ python3 -m venv venv
    ```
- Activar
    ```shell
    $ source venv/bin/activate
    ```
- Desactivar
    ```shell
    $ deactivate
    ```
- Flake
    ```shell
    $ flake8 --exclude venv/ --ignore=W291 --output-file flake8.txt  --max-line-length 120
    ```

## Config
- Copiar archivo de variables de entorno y editar el nuevo archivo `.env`
    ```shell
    $ cp .env.example .env
    ```

## To run the project locally

* cd to the project folder

* pip install -r requirements.txt

## Running
Ejecutar los siguientes comandos en terminales independientes
- Ejecutar la aplicación `Falcon`
    ```shell
    $ gunicorn app -b :8003 --reload --timeout 90
    ```
- Ejecutar el trabajador `Celery`
    ```shell
    $ celery -A config.celery worker --loglevel=INFO
    $ celery -A config.celery worker -n worker2 -P prefork -Q payments-queue
    ```
- Ejecutar el trabajador `Celery` para crontab
    ```shell
    $ celery -A config.celery beat
    ```


## Commands

- Migrate Products
    ```
    $ python commands.py migrate-products yes
    ```
- Migrate Db
    ```
    $ python commands.py migrate-db yes
    ```
- Delete all tables
    ```
    $ python commands.py delete-tables-db yes
    ```

### Run Test
Execute
```properties
coverage run -m pytest -v
```
To see results execute
```properties
coverage report -m
```
or
```properties
coverage html
```
and open htmlcov/index.html with your browser


### Run flake8
Execute
```
flake8 --exclude venv/,config/ --max-line-length 120
```

## Run pre-commit
Install
```
pre-commit install
```

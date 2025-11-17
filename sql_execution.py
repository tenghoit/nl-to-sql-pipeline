import mysql.connector as mc
from dotenv import load_dotenv
import os
import logging

load_dotenv()

def execute_query(generation: dict):
    logger = logging.getLogger(__name__)
    logger.setLevel(logging.DEBUG)
    with mc.connect(
        host="cscdata.centre.edu",
        user=os.environ["DB_USER"],        # change per team
        password=os.environ["DB_PASSWORD"],  # your team's password
        database="gravity_books"
    ) as conn:
        with conn.cursor(dictionary=True) as cursor:
            logger.debug(f"Connected to the database.")
            logger.debug(f"Executing SQL: {generation['sql']}")
            try:
                cursor.execute(generation['sql'])
                result = {'result': cursor.fetchall()}
                logger.debug(f"# Rows: {len(result['result'])}")
                results = result | generation # combine dicts
                return results
            except mc.Error as e:
                message = f"Error executing SQL: {e}"
                logger.error(message)
                raise Exception(message) from e

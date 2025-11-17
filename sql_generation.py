import ollama
from pydantic import BaseModel, ValidationError
from typing import Optional
import sqlparse
import logging
import datetime

class ReturnSchema(BaseModel):
    clean_query: str
    sql: str

system_message = """
You are responsible for generating mySQL queries based on user prompts.
Only generate syntactically correct mySQL SELECT queries. You may not use any other SQL commands.
Provide only one query per user prompt. Do not include any explanations or additional text.
ALWAYS use LIMIT to restrict the number of returned rows. Use a limit of {LIMIT_MAX} rows unless otherwise specified.

Respond in JSON format matching the fields below:
 - "clean_query": The exact user prompt given
 - "sql": The mySQL query

The database schema for Gravity Books is provided below.
Schema:
{schema}
"""

prompt_template = """
Generate a mySQL SELECT query based on the following user prompt:
User Prompt: {prompt}
"""

MODEL = "gemma3:4b"
LIMIT_MAX = 50

def generate_sql(prompt: str, schema: str, model: str):
    logger = logging.getLogger(__name__)
    logger.setLevel(logging.DEBUG)

    logger.info(f"Generating SQL for prompt: {prompt}")

    try:
        result = ollama.chat(
            model=model,
            messages= [
                {"role": "system","content": system_message.format(schema=schema, LIMIT_MAX=LIMIT_MAX)},
                {"role": "user","content": prompt_template.format(prompt=prompt)},
            ],
            format=ReturnSchema.model_json_schema(),
            options={"temperature": 0}
        )
    except Exception as e:
        raise Exception(f"Error while chatting: {e}") from e
    
    content = result.message.content

    try:
        content = ReturnSchema.model_validate_json(content).model_dump()
    except ValidationError as ve:
        raise ValueError(f"Invalid structure output: {ve}") from ve

    logger.info(f"Generated SQL content: {content['sql']}")

    try:
        content["sql"] = sql_validation(content["sql"])
        logger.info(f"Validated SQL: {content['sql']}")
        return content
    except ValueError as ve:
        logger.error(f"SQL Validation Error: {ve}")
        raise ValueError(f"SQL Validation Error: {ve}") from ve

def sql_validation(sql: str):
    not_allowed_keywords = ["INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE", ";"]
    for keyword in not_allowed_keywords:
        if keyword in sql.upper():
            raise ValueError(f"SQL query contains not allowed keyword: {keyword}")

    if "LIMIT" not in sql.upper():
        sql += f" LIMIT {LIMIT_MAX}"
    else:
        limit_value = sql.split("LIMIT")[-1].strip().split(" ")[0]
        if not limit_value.isdigit() or int(limit_value) > LIMIT_MAX:
            raise ValueError(f"SQL query contains invalid LIMIT value. The limit must be a number between 0 and {LIMIT_MAX}.")

    parsed = sqlparse.parse(sql)
    tables, a = extract_tables(parsed[0].tokens)
    columns, a = extract_columns(parsed[0].tokens)
    print("Extracted Tables:", tables)
    print("Extracted Columns:", columns)

    with open("db_schema/names.txt", "r") as f:
        table_names = f.read()
    schema_names = table_names.replace("\n", "").split(";")

    for table in tables:
        if table not in schema_names:
            raise ValueError(f"'{table}' not found in schema")

    for column in columns:
        if column not in schema_names:
            raise ValueError(f"'{column}' not found in schema")
        
    return sql

def extract_tables(token_list):
    tables = set()
    aliases = set()
    for token in token_list:
        if isinstance(token, sqlparse.sql.Identifier):
            if token.has_alias():
                aliases.add(token.get_alias())
            if not token.get_parent_name():
                tables.add(token.get_real_name())
        elif isinstance(token, sqlparse.sql.TokenList):
            t, a = extract_tables(token)
            tables.update(t)
            aliases.update(a)
    for table in aliases:
        if table in tables:
            tables.remove(table)
    return tables, aliases

def extract_columns(token_list):
    columns = set()
    aliases = set()
    for token in token_list:
        if isinstance(token, sqlparse.sql.Identifier):
            if token.has_alias():
                aliases.add(token.get_alias())
            col_name = token.get_real_name()
            if col_name:
                columns.add(col_name)
        elif isinstance(token, sqlparse.sql.TokenList):
            c, a = extract_columns(token)
            columns.update(c)
            aliases.update(a)

    for table in aliases:
        if table in columns:
            columns.remove(table)
    return columns, aliases

def main():
    with open("db_schema/schema.txt", "r") as f:
        table_schema = f.read()

    with open("db_schema/views.txt", "r") as f:
        view_schema = f.read()


    #user_prompt = input("Enter your question: ")
    #user_prompt = "customers who ordered a book in german"
    #response = generate_sql(user_prompt, table_schema, MODEL)
    #print("Generated SQL Query:")
    #print(response["sql"])

    test_sql = "SELECT title FROM chapter_books LIMIT 10"

    sql_validation(test_sql)

    #print("Generated SQL Query:")
    #print(response["sql"])
    

if __name__ ==  "__main__":
    main()
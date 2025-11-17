import ollama
import logging

def generate_nl_response(results: dict, model: str = "gemma3:4b") -> str:
    logger = logging.getLogger(__name__)
    logger.setLevel(logging.DEBUG)
    
    system_message = """
    You are an AI assistant that generates natural language responses based on SQL query results.
    Provide clear and concise answers to user queries using the data retrieved from the database.
    """

    user_message = f"""
    Based on the following SQL query results, provide a natural language response:

    Original Prompt: {results['clean_query']}
    SQL Query: {results['sql']}
    Results: {results['result']}
    """

    logger.debug(f"Generating NL response.")

    try:
        response = ollama.chat(
            model=model,
            messages=[
                {"role": "system", "content": system_message},
                {"role": "user", "content": user_message}
            ],
            options={"temperature": 0.5}
        )
        content = response.message.content
        if not content:
            message = "Received empty content from the model."
            logging.error(message)
            raise ValueError(message)
        return content
    except Exception as e:
        message = f"Error while generating NL response: {e}"
        logging.error(message)
        raise Exception(message) from e
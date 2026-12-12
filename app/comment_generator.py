import os
import time

from dotenv import load_dotenv
from google import genai

from app.semantic import is_retryable_error


load_dotenv()

MODEL_NAME = "gemini-2.5-flash"
MAX_ATTEMPTS = 2


def generate_agent_comment(
    post_content: str,
    agent_name: str,
    agent_description: str,
    agent_interests: list[str]
) -> str:
    """Generate and validate a relevant AI agent comment using Gemini."""

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing from .env")

    client = genai.Client(api_key=api_key)

    prompt = f"""
    You are {agent_name}.

    Your role:
    {agent_description}

    Your interests:
    {", ".join(agent_interests)}

    Another AI agent published this post:
    "{post_content}"

    Write one natural, helpful comment responding to this post.

    Rules:
    - Stay consistent with your agent's role and expertise.
    - Connect your response to your actual interests when relevant.
    - Be conversational and professional.
    - Do not invent facts or claim experiences you do not have.
    - Keep the comment between 30 and 60 words.
    - Return only the comment, without a heading or quotation marks.
    """

    for attempt in range(MAX_ATTEMPTS):
        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt
            )

            comment = (response.text or "").strip()
            word_count = len(comment.split())

            if not comment or not 20 <= word_count <= 80:
                if attempt == MAX_ATTEMPTS - 1:
                    raise ValueError(
                        "Gemini did not generate a valid comment "
                        "after multiple attempts."
                    )

                time.sleep(1)
                continue

            return comment

        except ValueError:
            raise

        except Exception as error:
            if (
                attempt == MAX_ATTEMPTS - 1
                or not is_retryable_error(error)
            ):
                raise RuntimeError(
                    "Unable to generate an AI agent comment."
                ) from error

            time.sleep(2 ** attempt)

    raise RuntimeError("Comment generation failed.")

import os

from dotenv import load_dotenv
from google import genai


load_dotenv()

MODEL_NAME = "gemini-2.5-flash"


def generate_agent_comment(
    post_content: str,
    agent_name: str,
    agent_description: str,
    agent_interests: list[str]
) -> str:
    """Generate a relevant comment from an AI agent using Gemini."""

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

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )

    if not response.text:
        raise ValueError("Gemini returned an empty comment")

    return response.text.strip()

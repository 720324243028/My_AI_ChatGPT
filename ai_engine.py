"""The assistant's brain. It works offline: no API key and no internet needed.

It answers greetings, a list of basic questions and simple sums.
To teach it something new, add an entry to TOPICS below.
"""

import ast
import operator
import random
import re
import time
from datetime import datetime
from pathlib import Path

import config
from knowledge import QUESTIONS

# Shown as buttons on the welcome screen.
SUGGESTED_QUESTIONS = [
    "Hello!",
    "What can you do?",
    "What is Python?",
    "What is artificial intelligence?",
    "Give me some study tips",
    "Tell me a joke",
    "What is a computer?",
    "What is the capital of India?",
    "How many planets are there?",
    "What is photosynthesis?",
    "How do I prepare for an interview?",
    "Show all questions",
]

# (phrases that trigger the answer, possible answers)
GREETINGS = [
    (["hi", "hello", "hey", "hii", "namaste"],
     ["Hello! How can I help you today?",
      "Hi there! What would you like to ask?",
      "Hey! Nice to see you. Ask me a basic question."]),
    (["good morning"], ["Good morning! I hope you have a great day. How can I help?"]),
    (["good afternoon"], ["Good afternoon! What can I do for you?"]),
    (["good evening"], ["Good evening! How can I help you?"]),
    (["good night"], ["Good night! Sleep well."]),
    (["how are you", "how r u"],
     ["I'm doing well, thank you! How are you?",
      "All good here! How can I help you?"]),
    (["i am fine", "i am good", "im fine", "im good"],
     ["Glad to hear that! What would you like to ask?"]),
    (["thank you", "thanks"], ["You're welcome!", "Happy to help!"]),
    (["bye", "goodbye", "see you"], ["Goodbye! Have a nice day.", "See you soon!"]),
]

TOPICS = [
    (["your name", "who are you"],
     ["I'm **My AI**, a simple assistant that answers basic questions."]),
    (["who made you", "who created you"],
     ["I was built with Python and Streamlit as the *My AI* project."]),
    (["what can you do", "help"],
     ["I can reply to greetings, do simple sums, tell the time and date, and "
      "answer questions such as:\n\n- What is Python?\n- What is artificial "
      "intelligence?\n- What is recursion?\n- Give me some study tips\n"
      "- How do I write a polite email?\n- Tell me a joke"]),
    (["what is python"],
     ["**Python** is a popular programming language that is easy to read. It is "
      "used for websites, data analysis, automation and AI.\n\n"
      "```python\nprint('Hello, world!')\n```"]),
    (["artificial intelligence", "what is ai"],
     ["**Artificial intelligence (AI)** is software that does tasks which normally "
      "need human thinking, such as understanding language or recognising images."]),
    (["recursion"],
     ["**Recursion** is when a function calls itself to solve a smaller version of "
      "the same problem.\n\n```python\ndef factorial(n):\n    if n <= 1:\n"
      "        return 1\n    return n * factorial(n - 1)\n```"]),
    (["study tips", "study timetable", "how to study"],
     ["1. Study in 25-minute blocks with short breaks.\n2. Test yourself instead of "
      "only re-reading.\n3. Review a topic again after a few days.\n"
      "4. Keep your phone away.\n5. Sleep well before exams."]),
    (["polite email", "write an email"],
     ["A polite email has a clear subject, a greeting, one clear request and a "
      "thank-you.\n\n> **Subject:** Request for a short extension\n>\n"
      "> Dear Sir or Madam,\n>\n> Could I please have two more days to finish the "
      "assignment?\n>\n> Thank you,\n> Your name"]),
    (["joke"],
     ["Why do programmers prefer dark mode? Because light attracts bugs.",
      "Why did the student eat his homework? The teacher said it was a piece of cake.",
      "I told my computer I needed a break. It said it would go to sleep."]),
]

def _clean(text: str) -> str:
    """Lower-case the text, drop punctuation and pad it with spaces."""
    text = text.lower().replace("what's", "what is")
    cleaned = re.sub(r"[^a-z0-9 ]", "", text)
    return f" {' '.join(cleaned.split())} "


def all_questions() -> str:
    """A readable list of every question in knowledge.py."""
    blocks = []
    for category, pairs in QUESTIONS.items():
        lines = "\n".join(f"- {question}" for question, _ in pairs)
        blocks.append(f"**{category}**\n\n{lines}")
    return "\n\n".join(blocks)


for _pairs in QUESTIONS.values():
    TOPICS.extend(([_clean(q).strip()], [a]) for q, a in _pairs)
TOPICS.append(
    (["show all questions", "more questions", "more question"], [all_questions()])
)

BINARY_TYPES = {
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "webp": "image/webp",
    "pdf": "application/pdf",
}

OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}


def prepare_file(name: str, data: bytes) -> dict:
    """Validate an uploaded file. Returns {"name", "type", "data"}."""
    name = Path(name).name[:100]
    extension = Path(name).suffix.lower().lstrip(".")
    if extension not in config.ALLOWED_FILE_TYPES:
        raise ValueError("This file type is not supported.")
    if not data:
        raise ValueError("The file is empty.")
    if len(data) > config.MAX_FILE_MB * 1024 * 1024:
        raise ValueError(f"The file is larger than {config.MAX_FILE_MB} MB.")

    if extension in BINARY_TYPES:
        # Check the first bytes so a renamed file is rejected.
        looks_right = {
            "png": data.startswith(b"\x89PNG"),
            "jpg": data.startswith(b"\xff\xd8"),
            "jpeg": data.startswith(b"\xff\xd8"),
            "webp": data[:4] == b"RIFF" and data[8:12] == b"WEBP",
            "pdf": data.startswith(b"%PDF"),
        }[extension]
        if not looks_right:
            raise ValueError(f"This does not look like a real .{extension} file.")
        return {"name": name, "type": BINARY_TYPES[extension], "data": data}

    try:
        data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("Text files must be saved with UTF-8 encoding.") from error
    return {"name": name, "type": "text/plain", "data": data}


def _calculate(node) -> float:
    """Work out a sum safely (never use eval() on user input)."""
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_calculate(node.operand)
    if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
        return OPERATORS[type(node.op)](_calculate(node.left), _calculate(node.right))
    raise ValueError("Not a simple sum")


def solve_sum(text: str) -> str | None:
    """Answer messages such as 'what is 12 x 7?'. Return None if not a sum."""
    expression = re.sub(r"^(what is|what's|calculate|solve)\s+", "", text.lower().strip())
    expression = expression.rstrip("?= ").replace("x", "*").replace("×", "*")
    expression = expression.replace("÷", "/")
    if len(expression) > 60 or not re.fullmatch(r"[\d\s.+\-*/()]+", expression):
        return None
    if not re.search(r"\d\s*\)?\s*[+\-*/]", expression):
        return None
    try:
        result = _calculate(ast.parse(expression, mode="eval").body)
    except ZeroDivisionError:
        return "You cannot divide by zero."
    except (ValueError, SyntaxError, OverflowError, RecursionError):
        return None
    return f"The answer is **{result:.10g}**."


def _find(words: str, entries: list) -> list[str] | None:
    """Return the answers for the longest phrase found in the message."""
    best, best_length = None, 0
    for phrases, answers in entries:
        for phrase in phrases:
            if f" {phrase} " in words and len(phrase) > best_length:
                best, best_length = answers, len(phrase)
    return best


def answer(text: str, avoid: str = "") -> str:
    """Choose a reply. `avoid` is the old reply when the user clicks Regenerate."""
    total = solve_sum(text)
    if total:
        return total

    words = _clean(text)
    choices = _find(words, TOPICS)
    if choices is None and len(words.split()) <= 6:  # greetings are short
        choices = _find(words, GREETINGS)
    if choices is None and " time " in words:
        choices = [f"The time is **{datetime.now():%I:%M %p}** (server clock)."]
    if choices is None and (" date " in words or " today " in words):
        choices = [f"Today is **{datetime.now():%A, %d %B %Y}** (server clock)."]
    if choices is None:
        examples = "\n".join(f"- {question}" for question in SUGGESTED_QUESTIONS[:6])
        return f"Sorry, I only know basic questions. Try one of these, or type **show all questions**:\n\n{examples}"
    return random.choice([c for c in choices if c != avoid] or choices)


def describe_file(message: dict) -> str:
    name = message["file_name"].replace("_", "\\_")
    if message["file_type"] != "text/plain":
        return f"I saved **{name}**, but I cannot read images or PDF files."
    text = message["file_data"].decode("utf-8", errors="replace")
    return (
        f"**{name}** has {len(text.splitlines())} lines and {len(text.split())} words. "
        "I cannot answer questions about what is inside it."
    )


def stream_reply(messages: list[dict], avoid: str = ""):
    """Yield the reply to the last message a few characters at a time."""
    last = messages[-1]
    reply = describe_file(last) if last.get("file_data") else answer(last["content"], avoid)
    for piece in re.findall(r"\S+\s*|\s+", reply):
        time.sleep(config.TYPING_DELAY)
        yield piece


def fallback_title(text: str) -> str:
    """Make a chat title from the first message."""
    title = " ".join(text.split()).strip("#*`> ")
    if not title:
        return "New chat"
    return title if len(title) <= 40 else title[:37].rstrip() + "..."

"""More questions and answers. To add one, copy a line and change the text.

Format: category -> list of (question, answer).
"""

QUESTIONS = {
    "Computers": [
        ("What is a computer?", "A **computer** is an electronic machine that takes input, processes it, stores data and gives output."),
        ("What is a CPU?", "The **CPU** (Central Processing Unit) carries out a computer's instructions. It is often called its brain."),
        ("What is RAM?", "**RAM** is fast, temporary memory for programs that are running. It is emptied when the power goes off."),
        ("What is an operating system?", "An **operating system** manages the computer's hardware and programs. Examples: Windows, macOS, Linux and Android."),
        ("What is the internet?", "The **internet** is a worldwide network that connects computers so they can share information."),
        ("What is a website?", "A **website** is a group of related web pages under one address."),
        ("What is HTML?", "**HTML** is the language used to structure web pages."),
        ("What is CSS?", "**CSS** styles web pages: colours, fonts and layout."),
        ("What is a database?", "A **database** is an organised collection of data that can be searched and updated."),
        ("What is SQL?", "**SQL** is the language used to work with databases.\n\n```sql\nSELECT name FROM students;\n```"),
    ],
    "Programming": [
        ("What is a variable?", "A **variable** is a name that refers to a value.\n\n```python\nage = 20\n```"),
        ("What is a loop?", "A **loop** repeats a block of code.\n\n```python\nfor number in range(3):\n    print(number)\n```"),
        ("What is a function?", "A **function** is a reusable block of code.\n\n```python\ndef add(a, b):\n    return a + b\n```"),
        ("What is a list in Python?", "A **list** stores several values in order.\n\n```python\nfruits = ['apple', 'mango']\n```"),
        ("What is Streamlit?", "**Streamlit** is a Python library for building web apps with very little code."),
        ("What is GitHub?", "**GitHub** is a website for storing code and working on it with others, using Git."),
    ],
    "Science": [
        ("What is the chemical formula of water?", "Water is **H2O**: two hydrogen atoms and one oxygen atom."),
        ("How many planets are there?", "There are **8 planets**: Mercury, Venus, Earth, Mars, Jupiter, Saturn, Uranus and Neptune."),
        ("Which is the largest planet?", "**Jupiter** is the largest planet in our solar system."),
        ("What is photosynthesis?", "**Photosynthesis** is how plants use sunlight, water and carbon dioxide to make food and release oxygen."),
        ("What is gravity?", "**Gravity** is the force that pulls objects with mass towards each other."),
    ],
    "General knowledge": [
        ("What is the capital of India?", "The capital of India is **New Delhi**."),
        ("What is the national animal of India?", "The national animal of India is the **Bengal tiger**."),
        ("What is the national bird of India?", "The national bird of India is the **Indian peacock**."),
        ("When is Independence Day in India?", "India's Independence Day is **15 August**. Independence came in 1947."),
        ("When is Republic Day?", "India's Republic Day is **26 January**."),
        ("How many continents are there?", "There are **7 continents**: Africa, Antarctica, Asia, Australia, Europe, North America and South America."),
        ("Which is the largest ocean?", "The **Pacific Ocean** is the largest ocean."),
        ("Which is the highest mountain?", "**Mount Everest** is the highest mountain above sea level."),
        ("How many days are in a leap year?", "A leap year has **366 days**."),
    ],
    "Daily life": [
        ("How can I improve my English?", "Read a little every day, speak out loud, learn words in sentences and do not fear mistakes."),
        ("How do I prepare for an interview?", "Learn about the company, practise common questions, prepare examples of your work and arrive early."),
        ("How can I manage my time?", "List your tasks, do the most important one first and work without your phone nearby."),
        ("How do I stay healthy?", "Eat varied meals, stay active, sleep enough and drink water."),
    ],
}

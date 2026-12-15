# My AI: a ChatGPT-style assistant

A multi-user chat website built with Python, Streamlit and SQLite.
It works **without any API key**: it replies to greetings, basic questions and simple sums.

Contents: [1. Folder structure](#1-folder-structure) · [2. Installation](#2-installation-in-vs-code) ·
[3. Database](#3-database) · [4. Authentication](#4-authentication) · [5. Assistant](#5-the-assistant) ·
[6. Interface](#6-interface) · [7. Testing](#7-testing) · [8. Deployment](#8-deployment) ·
[9. Troubleshooting](#9-troubleshooting) · [10. Limitations](#10-limitations)

## 1. Folder structure

```
My_AI_ChatGPT/
├── app.py                  Entry point: page routing and login guard
├── config.py               All settings and limits
├── database.py             Tables and every SQL query
├── auth.py                 Sign-up, login, password hashing, validation
├── ai_engine.py            Offline replies, sums, file checks, titles
├── knowledge.py            Questions and answers (add yours here)
├── pages/
│   ├── login.py            Login screen
│   ├── signup.py           Registration screen
│   └── settings.py         Profile, theme, password, export, delete
├── components/
│   ├── __init__.py         Marks the folder as a Python package
│   ├── session.py          Login session and theme
│   ├── sidebar.py          Navigation, chat list, profile
│   ├── chat_interface.py   Welcome screen, messages, input box
│   ├── export.py           Conversation downloads
│   └── markdown.py         Safe message formatting
├── static/
│   ├── style.css           Layout and mobile styles
│   └── light.css           Light mode colours
├── tests/                  Automated tests
├── .streamlit/
│   ├── config.toml         Dark theme and upload limit
│   └── secrets.toml.example
├── .env.example            Template for your secret settings
├── .gitignore              Keeps secrets and data out of GitHub
├── requirements.txt        Packages the app needs
└── requirements-dev.txt    Extra packages for testing
```

## 2. Installation in VS Code

**You need:** [Python 3.10 or newer](https://www.python.org/downloads/) (on Windows, tick
"Add python.exe to PATH"), [VS Code](https://code.visualstudio.com/) and Microsoft's
**Python** extension. No API key is needed.

1. Unzip the project.
2. In VS Code choose **File → Open Folder** and select `My_AI_ChatGPT`
   (the folder that directly contains `app.py`).
3. Open **Terminal → New Terminal** and run the commands for your system.

Windows (PowerShell):

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
```

If PowerShell blocks activation, run
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` and activate again.

macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
```

4. Press `Ctrl+Shift+P` (`Cmd+Shift+P` on Mac), choose **Python: Select Interpreter**,
   and pick the one inside `.venv`.
5. Start the app:

```bash
streamlit run app.py
```

Your browser opens `http://localhost:8501`. Sign up, log in and chat.
Stop the app with `Ctrl+C`.

## 3. Database

The tables are created automatically on first start in `data/my_ai.db`.
To create them by hand: `python database.py`

| Table | Columns |
|---|---|
| `users` | user_id, username, email, password_hash, theme, created_at |
| `chats` | chat_id, user_id, title, created_at, updated_at |
| `messages` | message_id, chat_id, role, content, file_name, file_type, file_data, created_at |
| `failed_logins` | attempt_id, identifier, created_at (for lockout) |

Deleting a user removes their chats and messages. Every chat query checks the owner,
so one user cannot read or change another's conversations through the app.
The database file itself is not encrypted: whoever runs the server can read it.

## 4. Authentication

- Passwords are hashed with **scrypt** and a random salt, using Python's standard library.
- Five wrong attempts lock the account for 15 minutes.
- Sessions are stored on the server, per browser tab, and expire after 60 idle minutes.
- Set `SIGNUP_CODE` to stop strangers from creating accounts.

## 5. The assistant

- Runs offline: no API key, no internet calls and no cost.
- Replies to greetings, a set list of basic questions, simple sums (`12 x 7`), time and date.
- It is **not** real AI. It matches key phrases, and does not remember earlier messages.
  Anything it does not know gets a list of suggested questions.
- You can attach one file per message (up to 5 MB). It counts the lines and words of
  text files, and cannot read images or PDFs.

To add a question, put a `(question, answer)` line in `knowledge.py`:

```python
("What is a keyboard?", "A **keyboard** is used to type text into a computer."),
```

Type **show all questions** in the chat to see the full list.

## 6. Interface

| Action | Where |
|---|---|
| New chat, search, open a chat, profile, logout | Left sidebar (tap the arrow on a phone) |
| Rename, delete, clear, download one chat | **⋯ Manage** above the conversation |
| Copy an answer | **📋 Copy**, then the copy icon on the box |
| Regenerate or retry | Button below the last message |
| Attach a file | Paperclip or + icon in the message box |
| New line | `Shift+Enter` |
| Light or dark mode | Sidebar or Settings |
| Clear all history, delete account | Settings |

## 7. Testing

```bash
pytest -v
```

The tests use a temporary database and need no internet.
`tests/test_app.py` runs the real Streamlit screens.

Then check by hand:

- [ ] Sign up, log out, log in
- [ ] Say hello and click each suggested question
- [ ] Ask "what is recursion" and check the code colouring and copy icon
- [ ] Upload a text file and an image
- [ ] Regenerate, rename, download, delete
- [ ] Switch to light mode and look at every screen
- [ ] Create a second account and confirm it sees no other chats
- [ ] Narrow the browser window to phone width

## 8. Deployment

### Put the code on GitHub

Create an empty repository on [github.com](https://github.com/new), then in the project folder:

```bash
git init
git add .
git status
```

**Check that `.env` is not in the list**, then:

```bash
git commit -m "My AI chatbot"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
git push -u origin main
```

### Streamlit Community Cloud

1. Sign in at [share.streamlit.io](https://share.streamlit.io) with GitHub.
2. Choose **Create app** and select your repository, branch `main`, file `app.py`.
3. In **Advanced settings**, pick Python 3.12 or newer and paste into **Secrets**:

```toml
SIGNUP_CODE = "choose-a-code"
```

4. Choose **Deploy**.

> **Important:** Community Cloud does not keep local files permanently. A restart or
> redeploy can erase the SQLite database, including all accounts and chats.
> It is fine for a demo, not for data you need to keep.

### Hosting that keeps your data

Use a server with a persistent disk, such as a virtual machine or a paid web service
with an attached disk (Render and Railway offer disks or volumes).

- Install: `pip install -r requirements.txt`
- Start: `streamlit run app.py --server.address 0.0.0.0 --server.port $PORT`
  (on your own VM, replace `$PORT` with `8501`)
- Environment variables: `SIGNUP_CODE` and
  `DATABASE_PATH` pointing into the disk, for example `/var/data/my_ai.db`
- Serve it over HTTPS so passwords are encrypted in transit, and back up the database file.

For many simultaneous users, move from SQLite to a hosted database such as PostgreSQL.

## 9. Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError` | Activate `.venv`, then `pip install -r requirements.txt` |
| `streamlit` is not recognised | `python -m streamlit run app.py` |
| Port already in use | `streamlit run app.py --server.port 8502` |

## 10. Limitations

- Refreshing the page logs you out (there is no "remember me" cookie).
- No email verification or password reset.
- Light mode is a CSS layer over Streamlit's dark theme. A Streamlit update could
  change some element colours; adjust `static/light.css` if so.

# Publish SAHAYAK to a public GitHub repository

1. Create a new repository on GitHub. Set visibility to **Public**. Do not add a README, license or `.gitignore` from GitHub because this project already contains them.
2. Extract the project ZIP and open Command Prompt in the extracted project root (the folder containing `docker-compose.yml`).
3. Run the following commands, replacing the example URL with your own repository URL:

```cmd
git init
git add .
git status
git commit -m "Prepare SAHAYAK Hackathon Round 2 prototype"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
```

4. Open the repository page in a private/incognito browser window to confirm that it is public and that the files are visible.
5. Before submitting, ask a friend to clone the repository and run `docker compose up --build`. Confirm that `http://localhost:8000` displays the SAHAYAK interface.
6. Record the real application in a video of 3 minutes or less, upload it to YouTube as Public or Unlisted, and paste the share URL into the hackathon submission form.

## Before `git add .`

- Never commit `.env`, real API keys, passwords, private documents or personal voice recordings.
- `.gitignore` excludes `.env`, the local SQLite database, uploads, voice recordings, virtual environments and Python bytecode.
- The sample manual in `data/manuals/` is safe demonstration content and should remain in the repository.

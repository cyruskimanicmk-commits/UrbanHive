# GitHub Setup Instructions for UrbanHive

Your local Git repository is ready! Follow these steps to connect it to GitHub:

## Step 1: Authenticate with GitHub CLI

Run this command and follow the prompts:

```powershell
gh auth login
```

Choose:
- **GitHub.com** (default)
- **HTTPS** (recommended)
- **Login with a web browser** (easiest)

## Step 2: Create Repository and Push (Automated)

Once authenticated, run:

```powershell
gh repo create UrbanHive --private --source=. --remote=origin --push
```

Or for a public repository:

```powershell
gh repo create UrbanHive --public --source=. --remote=origin --push
```

## Alternative: Manual Setup

If you prefer to create the repository manually:

### 1. Create Repository on GitHub.com
- Go to https://github.com/new
- Repository name: `UrbanHive`
- Choose Public or Private
- **DO NOT** initialize with README, .gitignore, or license
- Click "Create repository"

### 2. Connect and Push

```powershell
# Add remote (replace YOUR_USERNAME with your GitHub username)
git remote add origin https://github.com/YOUR_USERNAME/UrbanHive.git

# Push your code
git push -u origin main
```

## Verify

After pushing, visit your repository:
```
https://github.com/YOUR_USERNAME/UrbanHive
```

---

**Current Status:**
- ✅ Git repository initialized
- ✅ .gitignore created
- ✅ Initial commit made (518 files)
- ⏳ Waiting for GitHub authentication and repository creation















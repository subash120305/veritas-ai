# Git Credentials Quick Reference

## Current Configuration
```bash
git config --global credential.helper manager
git config --global credential.credentialStore wincredman
```

## If Credentials Stop Working

### Option 1: Clear and Re-login
```powershell
# Remove stored credentials
cmdkey /delete:LegacyGeneric:target=git:https://github.com

# Next git operation will prompt (only once)
git push
```

### Option 2: Generate GitHub PAT
1. Visit: https://github.com/settings/tokens
2. Generate new token (classic)
3. Give it 'repo' scope
4. Use token as password when prompted

## Common Issues

### "credential-manager-core not found"
```bash
git config --global credential.helper manager
```

### "Unknown credential store 'wincred'"
```bash
git config --global credential.credentialStore wincredman
```

### Check What's Stored
```powershell
cmdkey /list | Select-String "git"
```

### View All Git Config
```bash
git config --global --list
```

## Useful Aliases
```bash
git config --global alias.cred 'config --global --get-regexp credential'
git config --global alias.whoami '!echo "$(git config user.name) <$(git config user.email)>"'
```

Now you can use:
```bash
git cred       # Show credential config
git whoami     # Show your identity
```

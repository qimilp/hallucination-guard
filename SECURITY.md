# Security Policy

## Reporting Security Issues

If you discover a security vulnerability, please report it privately by emailing the maintainers.

## Sensitive Data Handling

This project follows these security practices:

### 1. No Hardcoded Secrets
- No API keys in source code
- No passwords in configuration files
- No private tokens in version control

### 2. Environment Variables
Sensitive data is loaded from environment variables:
```bash
cp .env.example .env
# Edit .env with your actual values (never commit this file)
```

### 3. Git Hygiene
```bash
# Check for secrets before committing
git diff --cached

# Use pre-commit hooks to scan for secrets
# See: https://github.com/Yelp/detect-secrets
```

### 4. Sensitive Files Ignored
The following are automatically ignored by `.gitignore`:
- `.env` files
- `*.pem`, `*.key` files
- `secrets/` directory
- Log files containing potential data

## Best Practices for Users

1. **Never commit `.env` files** - They are ignored by default
2. **Use app-specific passwords** - For email/API integrations
3. **Rotate credentials regularly** - Change keys every 90 days
4. **Audit your forks** - If you fork this repo, ensure no secrets leak

## Verification

To verify no secrets are in the repository:
```bash
# Search for potential secrets
grep -r "api_key\|password\|secret\|token" --include="*.py" .

# Use git-secrets for automated scanning
git secrets --scan
```

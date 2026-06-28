# Contributing

Thanks for your interest in this project. This is an open-source reference implementation — fork it, adapt it, and build on it.

## Getting Started

1. Fork the repository
2. Clone your fork
3. Copy environment templates — **never commit real secrets**
   ```bash
   cp backend/.env.example backend/.env
   cp frontend/.env.local.example frontend/.env.local
   ```
4. Follow setup instructions in [README.md](README.md)

## Security Rules

- Do **not** commit `.env`, API keys, database URLs, or patient audio files
- Use placeholder values in documentation only
- Report security issues privately (see [SECURITY.md](SECURITY.md))

## Pull Requests

- Keep changes focused and well-scoped
- Match existing code style and conventions
- Update README if you add new setup steps or env vars

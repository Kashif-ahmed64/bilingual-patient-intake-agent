# Security Policy

## ⚠️ Not a Medical Device

This project is a **portfolio / educational reference**. It is not FDA-cleared, HIPAA-certified, or intended for production clinical use without proper compliance review.

## Reporting Vulnerabilities

If you discover a security issue, please **do not** open a public GitHub issue with exploit details.

Contact the maintainer privately via GitHub profile or email listed on the repository.

## Secrets & PHI

**Never commit:**

- API keys (Deepgram, Groq, Supabase)
- Database connection strings with passwords
- Patient audio recordings or transcripts containing real PHI
- `.env` or `.env.local` files

Use the provided `.env.example` templates with placeholder values only.

## Deployment Checklist

Before going live, verify:

- [ ] All secrets loaded from environment variables
- [ ] `ENVIRONMENT=production` on the backend
- [ ] CORS restricted to your frontend domain
- [ ] Supabase RLS policies reviewed for your auth model
- [ ] Deepgram `mip_opt_out=True` enabled (already default in this codebase)

# Security

**Reporting.** Open a GitHub issue saying only that you have a security concern, without details. The maintainer will arrange a private channel.

**Supported versions.** Pre-release (0.1.x) only.

**Design rules**
- Credentials come from environment variables named in a config. They are never written to configs, logs or run records.
- `.env` files are git-ignored and refused by a pre-commit hook.
- Model output is untrusted text. It is never executed.
- Prompts sent to external providers must not contain personal information.
- Run records contain full prompts and responses. Review them before sharing.

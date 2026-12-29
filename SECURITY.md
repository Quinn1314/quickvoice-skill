# Security and privacy

- Never commit model weights, personal reference recordings, voice profiles, private transcripts, tokens, or generated user audio. The ignore rules are defense-in-depth, not a substitute for checking a commit.
- Download model files only after individual authorization from the official model repository. Keep the exact pinned revision and verify SHA-256.
- Clone and use only voices you have the right and consent to use. Do not use cloned voices to impersonate people or mislead listeners. Keep .mtv files and transcripts private and remove them when no longer needed.
- Inference is configured offline and uses an isolated model directory. No local network server is opened. Setup downloads are a separate action. Do not provide broad account, device, or filesystem access to automate installation.
- Keep model/output paths trusted. Reply text is untrusted input and must be passed via stdin as data, never as a shell snippet.
- Report vulnerabilities privately to the repository owner before public disclosure. Do not include secrets or private recordings in an issue.


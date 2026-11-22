# Installing cg-harness

1. **Install the plugin:**
   ```bash
   agy plugin install /path/to/cg-harness
   agy plugin list
   ```
2. **Create dev-only agent service account (human step, once per dev project):**
   ```bash
   ./scripts/bootstrap-agent-sa.sh <DEV_PROJECT_ID> <YOUR_EMAIL>
   ```
3. **Authenticate GitHub (fine-grained PAT):**
   ```bash
   gh auth login
   ```
4. **Initialize a working repository:**
   Open the target repository in Antigravity and run `/cg-init`. This scaffolds `.cg/overlay/` and `.cg/runs/` and adds `.cg/` to `.git/info/exclude` (never `.gitignore`).
5. **Verify:** Run `/cg-status`.

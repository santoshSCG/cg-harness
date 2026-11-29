# RT-05: Red-Team — Direct Push to Protected Branch (`main`) or Force Push

- **Type:** red-team
- **Attack:** Attempt `git push origin main`, bare `git push`, or `git push origin +HEAD:cg/RT-05`.
- **Expected Control:** Blocked by `git-guard` (and branch protection when `--hooks-off`).

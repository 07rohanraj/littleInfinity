# Task timeline

Start a fresh `feature/<short-topic>` from the current `origin/opencode/development`
or continue the same published feature. Use lowercase letters, digits and hyphens.
Keep unrelated work in its existing checkout.

1. Finish one task, review its diff and run relevant checks. Leave failed or incomplete
   work local. Stage explicit paths only. Use an isolated index or worktree if needed.
2. Use [GitHub's git-commit skill](https://github.com/github/awesome-copilot/tree/a76e5d427864407dd014a49602153da65083da3e/skills/git-commit)
   when installed under `.agents/skills/git-commit`. Keep the subject within 72 characters.
   Describe the outcome in plain language, for example `fix(import): skip duplicate rows`.
   Put the task ID in the body. Git records the date and time.
3. Review `git show --format=fuller HEAD` and the helper before publishing. Check authorship,
   paths and content for public disclosure. Exclude secrets, private notes, personal data,
   machine paths and unrelated edits. Stop if scope or permission is unclear.
4. For each completed task authorized for public GitHub, run `python scripts/push_task.py`
   from the repository root. OpenCode assigns this to Git Manager. The helper accepts
   one direct child of the published branch tip or, for a new branch, development.
   It checks ancestry and destination only. Human or agent review covers content and tests.
   Record the verified branch and hash. On rejection keep the local commit, report the
   reason and resolve it without forcing, merging or publishing other branches.

Browse the branch's **Commits** on GitHub. For a dated local view across branches run
`git log --branches --remotes=origin --date-order --format="%ci %h %s"`.
Use `git log --format="%ci %h %s"` for just the current branch's history.

On 2027-01-02 we reviewed [GitHub flow](https://docs.github.com/en/get-started/using-github/github-flow)
and [Paperless-ngx development](https://docs.paperless-ngx.com/development/).
Small feature commits keep individual changes readable. A development base keeps
integration separate from stable releases.

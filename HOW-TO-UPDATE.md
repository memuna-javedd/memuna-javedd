# How the profile image updates

The profile is two images (banner, then About, Skills and GitHub activity) in `assets/`, each with a light and a dark version.
A GitHub Action rebuilds it every day and whenever you edit `skills.txt`.

## Change skills
Edit `skills.txt` and commit. `+` is a skill you use regularly, `-` is one you know but use less often.
The image rebuilds itself within a minute or two.

## GitHub numbers
Contributions, commits and languages refresh daily. To refresh them right now,
open the repo's Actions tab, choose "Update profile image" and press "Run workflow".

## Change name, email or tagline
Edit the block marked "Edit these if your details change" at the top of `scripts/build_profile.py`.

## One-time setup
1. Put every file from this folder in the root of your `memuna-javedd/memuna-javedd` repo.
2. Repo Settings > Actions > General > Workflow permissions: choose "Read and write permissions".
3. Run the workflow once from the Actions tab.

Optional: to count private contributions, create a personal access token and save it as a repo secret named `PROFILE_TOKEN`.

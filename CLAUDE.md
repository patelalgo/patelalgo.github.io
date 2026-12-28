# Publishing rules for this site

The login lock can change at any time, because the owner can change the password from the login page.

- Pull the latest `main` right before every publish.
- Never rebuild `index.html` from an old copy or template. Keep the live `index.html`, including the `const K={...}` lock and the "Change password" form.
- Encrypt every new `app.json` with the public key in the live lock (`K.p`). A saved older key locks the owner out.
- Before publishing, open the code service link (`const G` in `index.html`) with `?a=pending`. If it does not answer `"none":true`, a password change is still being saved: wait, or the owner's new password is lost.
- Set the same new `v` in `app.json` and `version.json`.
- Keep `.github/workflows/password.yml` and `.github/otp/apply.mjs`. They apply a password change after the email code is accepted.
- Keep `d/shark/`, `.github/data/shark.py` and `.github/workflows/shark.yml`. The job adds Shark prices once a day and commits by itself, so pull before pushing.

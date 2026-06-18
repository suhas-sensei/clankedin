# Gmail Cold DM Helper

Local unpacked Chrome extension for Gmail.

## Install

1. Open `chrome://extensions`.
2. Turn on Developer mode.
3. Click `Load unpacked`.
4. Select this folder:

`/home/sensei/projects/clankedin/output/application_pack_5/gmail_cold_dm_extension`

## Use

1. Open Gmail and open an email from the person.
2. Type the company name, for example `Oviguide`, `Curately`, `Radiansys`, `ACROSSTEK`, or `Turing`.
3. Click `Search`. The extension uses the locally saved contact name for that company.
4. Edit the name manually if you want a different greeting.
5. Copy the generated draft and paste it wherever you want.

It does not send emails, does not read via Gmail API, and does not auto-write into compose. It only shows local templates and copyable text.

## Delete saved drafts

Inside Gmail, `Delete Saved` removes the matched company from extension search/autocomplete for this browser profile.

To permanently remove a company from the extension codebase too, run:

```bash
cd /home/sensei/projects/clankedin/output/application_pack_5/gmail_cold_dm_extension
node delete_saved_company.js "Oviguide"
```

Then reload the extension in `chrome://extensions` and refresh Gmail.

# Security

## Reporting a problem

Please do **not** open a public issue for a security problem. Use GitHub's
private reporting instead: **Security → Report a vulnerability** on this
repository. You will get an answer within a week.

## What Houselore does and does not do

- It runs inside your Home Assistant and never contacts the internet.
- Its cards can be read by every signed-in user, admin or not. They receive
  automation names, descriptions (never the part below `---`), on/off, times
  and the plain-words explanation of each automation. The raw configuration
  (YAML, templates, entity ids) is never sent to the browser.
- The diary is stored in Home Assistant's own `.storage` folder and is never
  sent anywhere.

## Supported versions

Only the latest release gets fixes.

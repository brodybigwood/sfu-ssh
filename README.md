# SFU VPN + SSH

One command to connect to SFU remote lab machines: `./sfu-ssh`

## Setup

```bash
cp .env.example .env
```

Edit `.env` and fill in each variable.

### MFA secret

To get your `MFA_SECRET`:

1. Log into the SFU MFA authenticator app
2. Export your MFA account as a QR code
3. Scan/parse the QR code to get the URI — it looks like:
   `otpauth://totp/SFU:user?secret=XXXXXXXXXXXXXXXX&issuer=SFU`
4. Take the `secret` value and set `MFA_SECRET=XXXXXXXXXXXXXXXX` in `.env`

## Usage

```bash
./sfu-ssh                    # pick a machine from the menu
./sfu-ssh fas-rla-01         # connect to a specific machine
./sfu-ssh user@fas-rla-01    # with a different user
```

Machine IDs without a domain get `.fas.sfu.ca` appended automatically.

## Hosts file

`hosts` contains available machine IDs, one per line. Pre-populated with Remote Lab A.

To refresh the list from SFU Guacamole:

```bash
python3 rla_scraper.py >> hosts
sort -u hosts -o hosts
```

View machines online: <https://gateway.its.sfu.ca/guacamole>

## Requirements

- Linux with `sudo` access
- `openfortivpn`
- `sshpass`
- `python3` with `playwright` and `python-dotenv`
- Playwright Chromium browser: `python3 -m playwright install chromium`

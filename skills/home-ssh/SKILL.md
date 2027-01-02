---
name: home-ssh
lane: sonic
owner: SonicScrewdriver
version: 0.0.0
description: "Repair login SSH across wonderland, agentdigital, and everland. Linux coordinates; each device authorizes published public keys; Setup handles the remaining device-local tap."
tier: deterministic
task: repair-home-ssh
max_input: 4000
output: ssh-mesh-proof
escalate_on: key-or-setup-tap-needed
---

# Home SSH

Use this when login SSH between the home machines fails, a key was rotated, or a coordinator needs to rebuild the mesh.

## Roles

- `everland` is Linux and the coordinator. It reads published public keys, authorizes those keys on everland, creates its own MCP token when that token is missing, then proves `ssh user@device`.
- `wonderland` and `agentdigital` publish their own login public keys. Each Mac authorizes peer keys only from Setup on that Mac.
- MarkSmith HTTP on `https://<device>.tailc7bdeb.ts.net:8443` is the coordination path while SSH is still refused.
- MCP tools `home.ssh.status` and `home.ssh.identity` are read-only. They report presence, never secret values or private keys.
- There is no public HTTP write that accepts an arbitrary SSH key.

## Live checks

- Tailnet names: `GET /api/system/space/tailscale`. Trust `wonderland`, `agentdigital`, and `everland`.
- Local identity: `GET /api/home-ssh/identity`. Public key, unix user, and whether port 22 answers. Never a private key.
- Mesh: `GET /api/home-ssh/status`. Includes MCP, GitHub, and bridge token presence as booleans.
- Port 22 can be open while login still fails. That is an authorized_keys or username mismatch, not a sleeping machine.

## Repair

- On the machine in front of you, Setup → Authorize home-network SSH. That host fetches peer public keys and writes them to this account's `authorized_keys`. The Settings badge stays until that tap is done. A login public key is not a Terminal command. Pasting `ssh-ed25519 …` into zsh reports `command not found`.
- If a peer still runs older MarkSmith, `/api/home-ssh/identity` is missing. Open Setup on that device after it is running this build. Do not paste a private key.
- Mac Authorize and Verify prove the other Mac. An everland identity 404 or refused port 22 stays on everland Setup. It does not keep the MacBook or iMac badge outstanding.
- After the Macs can publish, run reconcile on everland: `POST /api/home-ssh/reconcile`. If this session is not on everland, ask everland MarkSmith to reconcile.
- Usernames come from each host's identity. Do not assume `fredporter` on every machine.
- A replaced login key invalidates any Setup copy that hardcoded the old public key. Always read the live identity.

## Setup story

- Keep a Setup step only for the device that must tap: authorize on that host, encrypt that host's keys, paste a token only that user can supply, enable Remote Login if port 22 is closed, or install this MarkSmith build.
- Linux may create everland's own MCP token and authorize keys on everland. It does not encrypt a Mac key, paste a bridge token, or write a Mac `authorized_keys`.
- The SnackMachine bridge token is `snackbar/snackbar/bridge/token`, client `snackbar`. On the Macs it lives in the login Keychain. The Secret Store page never shows the value. A Mac that lacks the token copies it from Keychain Access on the Mac that already has it, then pastes it into Setup on the Mac that needs it.
- Clear an encrypt step only after the live private key is encrypted. A stored passphrase namespace is not proof: a failed encrypt can leave `snackbar/ssh/<host>/<purpose>-passphrase` present while the key still unlocks empty. Retry reuses that stored passphrase. Do not delete the namespace and do not mint a second passphrase while the key is still the same unencrypted key.

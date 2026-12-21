# Pwnfoundry

Build CTFs from a YAML file: pick the vulnerabilities you want, get a ready-to-run
jeopardy CTF (Docker) or a boot2root machine (Vagrant + Ansible).

> ⚠️ Everything Pwnfoundry builds is **vulnerable by design**. Run it on an isolated
> network, never on a machine exposed to the internet.

## Install

```bash
pipx install git+https://github.com/Huguxs/Pwnfoundry.git
# or, for development
python -m venv .venv && .venv/bin/pip install -e ".[dev]"
```

## Quick start

```bash
pwnfoundry list                        # available vulnerability modules
pwnfoundry init --type jeopardy        # writes an example pwnfoundry.yml
pwnfoundry validate pwnfoundry.yml     # shows what would be built
pwnfoundry build pwnfoundry.yml        # builds into out/<name>/
cd out/<name> && docker compose up -d --build
```

## The config file

```yaml
name: my-ctf
type: jeopardy          # or boot2root
seed: 1337              # same seed = same CTF; omit for a random one
flag_format: "PWNF{$token}"

challenges:
  - module: web/sqli-login       # a fixed module
    points: 150
  - pick:                        # random modules matching the filters
      category: web
      difficulty: easy
      count: 2

export:
  ctfd: true                     # also write ctfcli challenge.yml files
```

Every random choice (picked modules, flags, passwords) derives from the seed, so a
build is reproducible. The seed is written to `pwnfoundry.lock.json`.

## What you get

**Jeopardy** (`type: jeopardy`), Docker backend:

```
out/my-ctf/
├── compose.yml             # one hardened container per challenge
├── challenges/<slug>/      # build context of each challenge
├── ctfd/<slug>/challenge.yml   # if export.ctfd: import with ctfcli
├── solutions.json          # flags (organizers only!)
└── pwnfoundry.lock.json    # seed + modules used
```

**Boot2root** (`type: boot2root`), VM backend: modules are Ansible roles applied in
attack-chain order (`foothold`, then `privesc`).

```
out/my-box/
├── Vagrantfile
├── ansible/playbook.yml
├── ansible/roles/<role>/
├── solutions.json
└── pwnfoundry.lock.json
```

Then `vagrant up` to build the machine and `vagrant package` to export it.

## Modules

A module is a directory with a `module.yml` and one folder per backend. See
[docs/writing-modules.md](docs/writing-modules.md). Load your own modules with
`module_paths` in the config, or `--modules` on the CLI.

| Module | Jeopardy | Boot2root |
|---|---|---|
| `web/sqli-login` | ✅ | |
| `web/lfi-viewer` | ✅ | |
| `web/idor-invoices` | ✅ | |
| `web/xxe-stock` | ✅ | |
| `web/cmdi-ping` | ✅ | foothold (`web`) |
| `web/ssti-greeting` | ✅ | foothold (`dev`) |
| `linux/suid-find` | | privesc |
| `linux/sudo-misconfig` | | privesc |
| `linux/cron-writable-script` | | privesc |
| `linux/capabilities` | | privesc |

## Roadmap

- More modules (deserialization, pwn, crypto, more privesc…)
- Static "file" challenges (crypto, forensics, reverse) without a container
- Packer backend to export boot2root machines as OVA
- Per-team flags and instances
- Multi-machine networks

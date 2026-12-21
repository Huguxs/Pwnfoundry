# Writing a module

A module is one vulnerability. Its id is its path in the library, for example
`web/sqli-login` for `src/pwnfoundry/library/web/sqli-login/`.

```
web/my-vuln/
├── module.yml
├── docker/        # jeopardy support: a Docker build context
│   ├── Dockerfile
│   └── app.py.j2
└── ansible/       # boot2root support: a regular Ansible role
    ├── tasks/main.yml
    ├── handlers/main.yml
    ├── files/
    └── templates/
```

A module supports jeopardy if it has `docker/`, and boot2root if it has `ansible/`
and a `stage`. It can support both.

## module.yml

```yaml
name: Legacy admin portal       # title shown to players
category: web                   # web, linux, crypto, pwn...
difficulty: easy                # easy | medium | hard | insane
description: |                  # shown to players
  Log in as admin.
points: 100
author: you
tags: [sqli, auth-bypass]
ports: [5000]                   # jeopardy: container ports to expose
stage: foothold                 # boot2root: foothold | privesc
user: web                       # boot2root foothold: the user the player lands as
conflicts: [web/other-module]   # never used together with these
```

## Jeopardy: the docker/ folder

The folder is copied into the build output. Files ending in `.j2` are rendered
with Jinja2 and lose the suffix (`app.py.j2` gives `app.py`). Available variables:

| Variable | Value |
|---|---|
| `flag` | the flag of this challenge |
| `secret(label, length=16)` | a random hex string, stable for a given seed and label |
| `module_id` | the module id |

When the file itself uses `{{ }}` (Flask/Jinja templates), wrap that part in
`{% raw %}...{% endraw %}`.

Containers run with a read-only filesystem, a tmpfs on `/tmp`, no capabilities and
`no-new-privileges`. Make the app work in that setup: run it as a non-root user and
write only to `/tmp`.

## Themes (web challenges)

A web app can wrap its HTML in a believable skin (a bank, a blog, a shop, a
corporate intranet…) so the same vulnerability looks different on each build. The
skin is cosmetic only — never put the flag or anything solving-relevant in it.

The build pipeline drops a shared `theme.py` into every build context and picks a
theme from the seed (overridable with `theme:` in the config), passed to the app in
the `PF_THEME` environment variable. To use it:

```python
import theme

return theme.page(body_html, heading="Sign in", lead="Access your account")
```

`theme.page(body, *, title=None, heading=None, lead="")` returns a full HTML page
with the active theme's header, nav and footer around `body`. `body` is inserted
verbatim, so keep escaping any untrusted content yourself, exactly as before.

For this to work:

- the `Dockerfile` must copy the helper: `COPY theme.py /app/theme.py`;
- a boot2root foothold role must install it next to its app
  (`copy: {src: theme.py, dest: /opt/<app>/theme.py}`) and set
  `Environment=PF_THEME={{ theme | default('corp') }}` in its systemd unit.

See `web/sqli-login` (jeopardy) and `web/insecure-deser` (both backends) for the
full pattern.

## Boot2root: the ansible/ folder

It is a standard Ansible role, copied as-is (its `.j2` files are Ansible
templates). Roles receive two variables:

| Variable | Value |
|---|---|
| `flag` | the flag of this module |
| `player_user` | the `user` of the first foothold module: the account a privesc starts from |

- a `foothold` module creates its `user` and puts its flag in `/home/<user>/user.txt`
- a `privesc` module escalates from `player_user` (sudo rules, groups...) and puts
  its flag in `/root/root.txt`
- footholds that run a service must use distinct ports so they can share a machine

For per-build randomness inside a role, seed Ansible's `random` filter with the flag,
as `linux/sudo-misconfig` does: `{{ choices | random(seed=flag) }}`.

To share code between the container and the role, symlink it, as
`web/cmdi-ping/ansible/files/app.py` does.

## Checklist

- `pwnfoundry show <id>` loads the module
- `pytest` passes
- build a CTF using the module and solve it end to end
